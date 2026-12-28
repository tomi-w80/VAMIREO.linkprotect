import re

from app.models import Audit, User
from app.security import create_id

from .passwords import hash_password, policy_violations


def username_normal(value: str) -> str:
    value = value.strip().lower()
    if not re.fullmatch(r"[a-z0-9][a-z0-9._-]{2,63}", value):
        raise ValueError("Benutzername: 3 bis 64 Zeichen (a-z, 0-9, Punkt, Unterstrich, Bindestrich)")
    return value


def clean_email(value: str | None) -> str:
    """Empty or a plain address; anything else is dropped so that it can never reach a mail header."""
    value = (value or "").strip()
    return value if len(value) <= 254 and re.fullmatch(r"[^@\s<>,;:\"()\[\]]+@[A-Za-z0-9.-]+", value) else ""


def new_user(name: str, display: str, password: str, role="none", email=""):
    name = username_normal(name)
    problems = policy_violations(password, name)
    if problems:
        raise ValueError(" ".join(problems))
    if not display.strip():
        raise ValueError("Anzeigename fehlt.")
    return User(
        id=create_id(),
        username=name,
        display_name=display.strip(),
        email=clean_email(email),
        role=role,
        source="local",
        password_hash=hash_password(password),
        password_change_required=True,
        active=True,
        recovery_hashes=[],
        mail_prefs={},
    )


def public(user: User):
    return {
        "id": user.id,
        "username": user.username,
        "display_name": user.display_name,
        "email": user.email,
        "role": user.role,
        "source": user.source,
        "active": user.active,
        "mfa": bool(user.mfa_secret),
        "password_change_required": user.password_change_required,
        "avatar_version": user.avatar_version,
        "last_login_at": user.last_login_at.isoformat() if user.last_login_at else None,
    }


def audit(db, event: str, subject: str, actor: str | None = None, details: dict | None = None, area: str = "sys"):
    """Append-only entry. `details` must never contain secrets, target URLs or, for Sys, link data."""
    db.add(Audit(event=event, subject=subject, actor=actor, details=details or None, area=area))


def changes(before: dict, after: dict, hidden: tuple[str, ...] = ()) -> dict:
    """Before/after of changed fields; hidden fields only state that they changed."""
    return {
        k: "geändert" if k in hidden else {"vorher": before.get(k), "nachher": after[k]}
        for k in after
        if before.get(k) != after[k]
    }
