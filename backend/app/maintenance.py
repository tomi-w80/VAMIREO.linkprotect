"""Hourly cleanup according to the retention periods in Sys."""

from datetime import timedelta

from sqlalchemy import delete, or_, text

from app import service, settings_store
from app.models import Attempt, Audit, KerberosReplay, MailMessage, Notification, UserSession, now


def cleanup(db) -> dict[str, int]:
    limits = settings_store.load(db)
    current = now()
    removed = service.purge(db)
    statements = {
        "sessions": delete(UserSession).where(
            or_(UserSession.absolute_until <= current, UserSession.idle_until <= current)
        ),
        "attempts": delete(Attempt).where(Attempt.window_start < current - timedelta(days=1)),
        "replay": delete(KerberosReplay).where(KerberosReplay.seen_at < current - timedelta(days=1)),
        "notifications": delete(Notification).where(
            Notification.read_at < current - timedelta(days=limits.notification_retention_days)
        ),
        "mails": delete(MailMessage).where(
            MailMessage.status.in_(("sent", "failed")),
            MailMessage.created_at < current - timedelta(days=limits.mail_log_retention_days),
        ),
    }
    for name, statement in statements.items():
        removed[name] = db.execute(statement).rowcount
    db.commit()
    if db.get_bind().dialect.name == "postgresql":
        # Transaction-local exception from the append-only trigger, for retention only.
        db.execute(text("SET LOCAL linkprotect.audit_retention = 'on'"))
    oldest = current - timedelta(days=limits.audit_retention_months * 31)
    removed["audit"] = db.execute(delete(Audit).where(Audit.created_at < oldest)).rowcount
    db.commit()
    return removed
