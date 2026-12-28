"""Notifications for the bell, optionally accompanied by a mail."""

from sqlalchemy import select

from app import authz
from app.mail import outbox
from app.models import Notification, Role, User

# kind -> (label, permission needed to receive it or None, mail template or None)
KINDS: dict[str, tuple[str, str | None, str | None]] = {
    "review_requested": ("Neue Freigabeanfragen", "link.decide", "review_requested"),
    "review_decided": ("Entscheidungen über eigene Anfragen", None, "review_decided"),
    "mail_failed": ("Fehlgeschlagener E-Mail-Versand", "sys.mail.log", None),
}


def notify(db, public_url: str, user: User, kind: str, text: str, target: str, context=None, related="") -> None:
    db.add(Notification(user_id=user.id, kind=kind, text=text, target=target))
    template = KINDS[kind][2]
    if template and user.email and (user.mail_prefs or {}).get(kind, True):
        outbox.queue_mail(
            db,
            template,
            user.email,
            {"name": user.display_name, "link": public_url + target, **(context or {})},
            related,
            user_id=user.id,
        )


def holders(db, permission: str) -> list[User]:
    """Active accounts that currently hold a permission."""
    users = db.scalars(select(User).join(Role, Role.id == User.role).where(User.active.is_(True)).order_by(User.id))
    return [u for u in users if permission in authz.permissions(db, u)]
