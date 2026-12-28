import re

from app.models import Audit, User
from app.security import create_id

from .passwords import hash_password, policy_violations

ROLES = {
    "none": {"label": "Keine Rechte", "permissions": []},
    "sys_admin": {
        "label": "Systemadministration",
        "permissions": [
            "sys.users.read",
            "sys.users.write",
            "sys.organization.read",
            "sys.organization.write",
            "sys.audit.read",
            "sys.ldap.read",
            "sys.ldap.write",
            "sys.kerberos.read",
            "sys.kerberos.write",
        ],
    },
    "reviewer": {"label": "Linkprüfung", "permissions": ["link.read", "link.decide"]},
}


def username_normal(value: str) -> str:
    value = value.strip().lower()
    if not re.fullmatch(r"[a-z0-9][a-z0-9._-]{2,63}", value):
        raise ValueError("Benutzername: 3 bis 64 Zeichen (a-z, 0-9, Punkt, Unterstrich, Bindestrich)")
    return value


def new_user(name: str, display: str, password: str, role="none"):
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
        role=role,
        source="local",
        password_hash=hash_password(password),
        password_change_required=True,
        active=True,
        recovery_hashes=[],
    )


def public(user: User):
    return {
        "id": user.id,
        "username": user.username,
        "display_name": user.display_name,
        "role": user.role,
        "source": user.source,
        "active": user.active,
        "mfa": bool(user.mfa_secret),
        "password_change_required": user.password_change_required,
    }


def audit(db, event: str, subject: str, actor: str | None = None):
    db.add(Audit(event=event, subject=subject, actor=actor))
