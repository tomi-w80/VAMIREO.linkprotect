"""Transactional mail queue. Domain code only calls `queue_mail`; the worker talks to SMTP."""

import logging
from datetime import datetime, timedelta

from sqlalchemy import or_, select

from app import authz
from app.models import MailMessage, Notification, Organization, Role, User, now
from app.security import create_id

from . import smtp, templates

log = logging.getLogger(__name__)
PRODUCT = "VAMIREO.linkprotect"
BACKOFF = (timedelta(minutes=1), timedelta(minutes=5), timedelta(minutes=15), timedelta(hours=1), timedelta(hours=4))
LEASE = timedelta(minutes=5)
BATCH = 20


def make_message_id(from_address: str) -> str:
    domain = from_address.rsplit("@", 1)[-1] if "@" in from_address else "linkprotect.invalid"
    return f"<{create_id()}@{domain}>"


def queue_mail(
    db,
    template_key: str,
    recipient: str,
    context: dict[str, str],
    related_object: str = "",
    *,
    user_id: str | None = None,
    idempotency_key: str | None = None,
) -> MailMessage | None:
    """Queues within the caller's transaction. Returns None if nothing can or must be sent."""
    cfg = smtp.get_config(db)
    if not cfg.enabled or not recipient:
        return None
    if idempotency_key and db.scalar(select(MailMessage.id).where(MailMessage.idempotency_key == idempotency_key)):
        return None
    organization = db.get(Organization, 1)
    values = {"anwendung": PRODUCT, "organisation": organization.name if organization else "", **context}
    rendered = templates.render(db, template_key, values)
    message = MailMessage(
        id=create_id(),
        idempotency_key=idempotency_key,
        template_key=template_key,
        recipient=recipient,
        user_id=user_id,
        subject=rendered.subject,
        body=rendered.body,
        related_object=related_object,
        status="pending",
        attempts=0,
        max_attempts=cfg.max_attempts,
        next_attempt_at=now(),
        message_id=make_message_id(cfg.from_address),
    )
    db.add(message)
    return message


def _claim(db, current: datetime) -> list[MailMessage]:
    rows = list(
        db.scalars(
            select(MailMessage)
            .where(
                or_(
                    (MailMessage.status == "pending") & (MailMessage.next_attempt_at <= current),
                    (MailMessage.status == "sending") & (MailMessage.lease_until < current),
                )
            )
            .order_by(MailMessage.next_attempt_at)
            .limit(BATCH)
            .with_for_update(skip_locked=True)
        )
    )
    for message in rows:
        message.status = "sending"
        message.lease_until = current + LEASE
    db.commit()
    return rows


def _notify_admins(db, message: MailMessage) -> None:
    for user in db.scalars(select(User).join(Role, Role.id == User.role).where(User.active.is_(True))):
        if "sys.mail.log" in authz.permissions(db, user):
            db.add(
                Notification(
                    user_id=user.id,
                    kind="mail_failed",
                    text="Eine E-Mail konnte endgültig nicht versendet werden.",
                    target="/app/sys/mail?status=failed",
                )
            )


def _failed(db, message: MailMessage, error: str, current: datetime) -> None:
    message.attempts += 1
    message.last_error = error[:300]
    message.lease_until = None
    if message.attempts >= message.max_attempts:
        message.status = "failed"
        message.next_attempt_at = None
        _notify_admins(db, message)
    else:
        message.status = "pending"
        message.next_attempt_at = current + BACKOFF[min(message.attempts - 1, len(BACKOFF) - 1)]


def dispatch_due(db, key: bytes) -> dict[str, int]:
    counts = {"sent": 0, "retry": 0, "failed": 0}
    cfg = smtp.get_config(db)
    if not cfg.enabled:
        db.rollback()
        return counts
    for message in _claim(db, now()):
        try:
            smtp.send(cfg, key, smtp.OutgoingMail(message.recipient, message.subject, message.body, message.message_id))
        except smtp.SmtpError as exc:
            _failed(db, message, str(exc), now())
            counts["failed" if message.status == "failed" else "retry"] += 1
        else:
            message.status = "sent"
            message.sent_at = now()
            message.attempts += 1
            message.lease_until = None
            message.next_attempt_at = None
            message.last_error = ""
            counts["sent"] += 1
        db.commit()
    return counts


def requeue(message: MailMessage) -> None:
    message.status = "pending"
    message.attempts = 0
    message.next_attempt_at = now()
    message.lease_until = None
    message.last_error = ""
