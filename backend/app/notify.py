"""Notifications for the bell, optionally accompanied by a mail."""

from sqlalchemy import select

from app import authz, settings_store
from app.mail import outbox
from app.models import Notification, Role, User

# kind -> (label, permission needed to receive it or None, mail template or None)
KINDS: dict[str, tuple[str, str | None, str | None]] = {
    "review_requested": ("Neue Freigabeanfragen", "link.decide", "review_requested"),
    "review_decided": ("Entscheidungen über eigene Anfragen", None, "review_decided"),
    "mail_failed": ("Fehlgeschlagener E-Mail-Versand", "sys.mail.log", None),
}


def notify(
    db, public_url: str, user: User, kind: str, text: str, target: str, context=None, related="", mail=True
) -> None:
    db.add(Notification(user_id=user.id, kind=kind, text=text, target=target))
    template = KINDS[kind][2]
    if mail and template and user.email and (user.mail_prefs or {}).get(kind, True):
        outbox.queue_mail(
            db,
            template,
            user.email,
            {"name": user.display_name, "link": public_url + target, **(context or {})},
            related,
            user_id=user.id,
        )


def review_requested(db, public_url: str, text: str, target: str, related: str) -> None:
    """The bell always reaches every reviewer; Sys decides who gets the mail."""
    settings = settings_store.load(db)
    shared = settings.review_mail_address if settings.review_mail_to != "reviewers" else ""
    for user in holders(db, "link.decide"):
        personal = settings.review_mail_to != "shared" and user.email.lower() != shared.lower()
        notify(db, public_url, user, "review_requested", text, target, related=related, mail=personal)
    if shared:
        context = {"name": "Linkprüfung", "link": public_url + target}
        outbox.queue_mail(db, "review_requested", shared, context, related)


def holders(db, permission: str) -> list[User]:
    """Active accounts that currently hold a permission."""
    users = db.scalars(select(User).join(Role, Role.id == User.role).where(User.active.is_(True)).order_by(User.id))
    return [u for u in users if permission in authz.permissions(db, u)]
