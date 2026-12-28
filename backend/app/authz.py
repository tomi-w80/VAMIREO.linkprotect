"""Permission catalogue. Rights are always evaluated on the server, per request."""

from app.models import Role, User

SYS = "sys"
WORK = "work"

# id -> (area, group, label)
PERMISSIONS: dict[str, tuple[str, str, str]] = {
    "sys.users.read": (SYS, "Benutzer und Rechte", "Benutzer sehen"),
    "sys.users.write": (SYS, "Benutzer und Rechte", "Benutzer anlegen, ändern und zurücksetzen"),
    "sys.roles.read": (SYS, "Benutzer und Rechte", "Rollen und Rechte sehen"),
    "sys.roles.write": (SYS, "Benutzer und Rechte", "Rollen und Rechte ändern"),
    "sys.organization.read": (SYS, "Organisation", "Organisation sehen"),
    "sys.organization.write": (SYS, "Organisation", "Organisation und Logo ändern"),
    "sys.ldap.read": (SYS, "Anbindungen", "Verzeichnisdienst sehen"),
    "sys.ldap.write": (SYS, "Anbindungen", "Verzeichnisdienst ändern und testen"),
    "sys.kerberos.read": (SYS, "Anbindungen", "Windows-Anmeldung sehen"),
    "sys.kerberos.write": (SYS, "Anbindungen", "Windows-Anmeldung ändern"),
    "sys.mail.read": (SYS, "Anbindungen", "E-Mail-Versand und Vorlagen sehen"),
    "sys.mail.write": (SYS, "Anbindungen", "E-Mail-Versand und Vorlagen ändern, Testmail senden"),
    "sys.mail.log": (SYS, "Anbindungen", "Versandprotokoll sehen und erneut senden"),
    "sys.mail.content": (SYS, "Anbindungen", "Inhalte versendeter E-Mails sehen"),
    "sys.settings.read": (SYS, "System", "Einstellungen sehen"),
    "sys.settings.write": (SYS, "System", "Einstellungen ändern"),
    "sys.audit.read": (SYS, "System", "Audit-Protokoll sehen"),
    "link.read": (WORK, "Links", "Übersicht und Links sehen (nur Domain)"),
    "link.inspect": (WORK, "Links", "Vollständige Zieladresse entschärft ansehen"),
    "link.decide": (WORK, "Links", "Links freigeben, sperren und Freigaben widerrufen"),
    "rule.read": (WORK, "Regeln", "Domain-Regeln sehen"),
    "rule.write": (WORK, "Regeln", "Domain-Regeln ändern"),
    "stats.read": (WORK, "Auswertung", "Statistik sehen"),
    "link.audit": (WORK, "Auswertung", "Fachliches Protokoll sehen"),
}
ALL_SYS = frozenset(k for k, v in PERMISSIONS.items() if v[0] == SYS)


def role_permissions(role: Role | None) -> frozenset[str]:
    if role is None:
        return frozenset()
    if role.id == "sys_admin":
        return ALL_SYS
    return frozenset(p for p in role.permissions if p in PERMISSIONS and PERMISSIONS[p][0] == role.area)


def permissions(db, user: User) -> frozenset[str]:
    role = db.get(Role, user.role)
    # Defence in depth: a directory account never receives Sys rights, whatever the database says.
    if role is None or (role.area == SYS and user.source != "local"):
        return frozenset()
    return role_permissions(role)


def is_sys(db, user: User) -> bool:
    role = db.get(Role, user.role)
    return role is None or role.area == SYS


def covers(actor: frozenset[str], role: Role | None) -> bool:
    """Nobody may hand out, change or take over Sys rights they do not hold themselves."""
    return all(p in actor for p in role_permissions(role) if PERMISSIONS[p][0] == SYS)
