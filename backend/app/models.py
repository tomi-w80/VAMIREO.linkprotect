from datetime import UTC, date, datetime

from sqlalchemy import DDL, JSON, Boolean, Date, DateTime, ForeignKey, Integer, LargeBinary, String, Text, event
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def now() -> datetime:
    return datetime.now(UTC)


class Base(DeclarativeBase):
    pass


class Link(Base):
    __tablename__ = "links"
    id: Mapped[str] = mapped_column(String(48), primary_key=True)
    ciphertext: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    host: Mapped[str] = mapped_column(String(253), index=True)
    scheme: Mapped[str] = mapped_column(String(5))
    state: Mapped[str] = mapped_column(String(16), default="new")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    opens: Mapped[int] = mapped_column(Integer, default=0)
    # Keyed digest of the full URL: one decision covers every reference to the same target.
    url_hash: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    requested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Rule(Base):
    __tablename__ = "domain_rules"
    host: Mapped[str] = mapped_column(String(253), primary_key=True)
    action: Mapped[str] = mapped_column(String(5))
    note: Mapped[str] = mapped_column(String(300), default="")
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by: Mapped[str | None] = mapped_column(String(48), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class UrlDecision(Base):
    """Decision for exactly one URL, stored without the URL itself."""

    __tablename__ = "url_decisions"
    url_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    host: Mapped[str] = mapped_column(String(253), index=True)
    action: Mapped[str] = mapped_column(String(5))
    note: Mapped[str] = mapped_column(String(300), default="")
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    decided_by: Mapped[str | None] = mapped_column(String(48), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class DailyStat(Base):
    """Daily counters without any reference to persons, links or domains."""

    __tablename__ = "daily_stats"
    day: Mapped[date] = mapped_column(Date, primary_key=True)
    metric: Mapped[str] = mapped_column(String(24), primary_key=True)
    count: Mapped[int] = mapped_column(Integer, default=0)


class Audit(Base):
    __tablename__ = "audit"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    event: Mapped[str] = mapped_column(String(32))
    subject: Mapped[str] = mapped_column(String(253))
    actor: Mapped[str | None] = mapped_column(String(48), nullable=True)
    area: Mapped[str] = mapped_column(String(8), default="sys")
    details: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, index=True)


# Append-only on PostgreSQL. Only the retention job may delete, by setting a transaction-local flag.
AUDIT_GUARD = (
    """
CREATE OR REPLACE FUNCTION audit_append_only() RETURNS trigger AS $fn$
BEGIN
  IF TG_OP = 'DELETE' AND current_setting('linkprotect.audit_retention', true) = 'on' THEN
    RETURN OLD;
  END IF;
  RAISE EXCEPTION 'audit is append-only';
END;
$fn$ LANGUAGE plpgsql
""",
    "CREATE TRIGGER audit_no_change BEFORE UPDATE OR DELETE ON audit FOR EACH ROW EXECUTE FUNCTION audit_append_only()",
    "CREATE TRIGGER audit_no_truncate BEFORE TRUNCATE ON audit FOR EACH STATEMENT EXECUTE FUNCTION audit_append_only()",
)
for _statement in AUDIT_GUARD:
    event.listen(Audit.__table__, "after_create", DDL(_statement).execute_if(dialect="postgresql"))


class Role(Base):
    """A role belongs to exactly one area; Sys and domain rights can never be mixed."""

    __tablename__ = "roles"
    id: Mapped[str] = mapped_column(String(48), primary_key=True)
    name: Mapped[str] = mapped_column(String(80), unique=True)
    description: Mapped[str] = mapped_column(String(300), default="")
    area: Mapped[str] = mapped_column(String(8))
    builtin: Mapped[bool] = mapped_column(Boolean, default=False)
    permissions: Mapped[list[str]] = mapped_column(JSON, default=list)
    revision: Mapped[int] = mapped_column(Integer, default=1)


BUILTIN_ROLES = [
    {
        "id": "none",
        "name": "Keine Rechte",
        "description": "Ausgangszustand neuer Konten: eigene Anfragen, Info und Handbuch.",
        "area": "work",
        "builtin": True,
        "permissions": [],
        "revision": 1,
    },
    {
        "id": "sys_admin",
        "name": "Systemadministration",
        "description": "Alle Sys-Rechte, keine fachlichen Rechte. Nur für lokale Konten.",
        "area": "sys",
        "builtin": True,
        "permissions": [],
        "revision": 1,
    },
    {
        "id": "reviewer",
        "name": "Linkprüfung",
        "description": "Links prüfen, freigeben und sperren, Regeln pflegen, Statistik ansehen.",
        "area": "work",
        "builtin": True,
        "permissions": [
            "link.read",
            "link.inspect",
            "link.decide",
            "rule.read",
            "rule.write",
            "stats.read",
            "link.audit",
        ],
        "revision": 1,
    },
]


@event.listens_for(Role.__table__, "after_create")
def _seed_roles(target, connection, **_):
    connection.execute(target.insert(), BUILTIN_ROLES)


class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String(48), primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(128))
    email: Mapped[str] = mapped_column(String(254), default="")
    role: Mapped[str] = mapped_column(ForeignKey("roles.id"), default="none", index=True)
    source: Mapped[str] = mapped_column(String(16), default="local")
    directory_id: Mapped[str | None] = mapped_column(String(36), unique=True, index=True, nullable=True)
    password_hash: Mapped[str] = mapped_column(Text)
    password_change_required: Mapped[bool] = mapped_column(Boolean, default=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    mfa_secret: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    mfa_step: Mapped[int | None] = mapped_column(Integer, nullable=True)
    recovery_hashes: Mapped[list[str]] = mapped_column(JSON, default=list)
    avatar: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True, deferred=True)
    avatar_version: Mapped[str | None] = mapped_column(String(16), nullable=True)
    mail_prefs: Mapped[dict[str, bool]] = mapped_column(JSON, default=dict)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class UserSession(Base):
    __tablename__ = "user_sessions"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    stage: Mapped[str] = mapped_column(String(24))
    directory_revision: Mapped[int | None] = mapped_column(Integer, nullable=True)
    directory_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    kerberos_revision: Mapped[int | None] = mapped_column(Integer, nullable=True)
    pending_mfa: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    idle_until: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    absolute_until: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Attempt(Base):
    __tablename__ = "auth_attempts"
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    window_start: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    count: Mapped[int] = mapped_column(Integer)


class Organization(Base):
    __tablename__ = "organization"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200), default="")
    short_name: Mapped[str] = mapped_column(String(80), default="")
    address: Mapped[str] = mapped_column(String(300), default="")
    phone: Mapped[str] = mapped_column(String(64), default="")
    email: Mapped[str] = mapped_column(String(200), default="")
    website: Mapped[str] = mapped_column(String(300), default="")
    logo: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)


class LdapConfig(Base):
    __tablename__ = "ldap_config"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    host: Mapped[str] = mapped_column(String(253), default="")
    security: Mapped[str] = mapped_column(String(12), default="ldaps")
    base_dn: Mapped[str] = mapped_column(String(1024), default="")
    bind_dn: Mapped[str] = mapped_column(String(1024), default="")
    bind_password_enc: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    access_group_dn: Mapped[str] = mapped_column(String(1024), default="")
    ca_certificates_pem: Mapped[str] = mapped_column(Text, default="")
    revision: Mapped[int] = mapped_column(Integer, default=1)


class KerberosConfig(Base):
    __tablename__ = "kerberos_config"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    realm: Mapped[str] = mapped_column(String(253), default="")
    auto_login: Mapped[bool] = mapped_column(Boolean, default=False)
    revision: Mapped[int] = mapped_column(Integer, default=1)


class KerberosReplay(Base):
    __tablename__ = "kerberos_replay"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class LinkRequest(Base):
    """Signed-in person who asked for a review; removed together with the link."""

    __tablename__ = "link_requests"
    link_id: Mapped[str] = mapped_column(ForeignKey("links.id", ondelete="CASCADE"), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Setting(Base):
    __tablename__ = "settings"
    key: Mapped[str] = mapped_column(String(48), primary_key=True)
    value: Mapped[dict] = mapped_column(JSON, default=dict)
    revision: Mapped[int] = mapped_column(Integer, default=1)


class Notification(Base):
    __tablename__ = "notifications"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(32))
    text: Mapped[str] = mapped_column(String(300))
    target: Mapped[str] = mapped_column(String(200), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class SmtpConfig(Base):
    __tablename__ = "smtp_config"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    host: Mapped[str] = mapped_column(String(253), default="")
    port: Mapped[int] = mapped_column(Integer, default=587)
    security: Mapped[str] = mapped_column(String(12), default="starttls")
    username: Mapped[str] = mapped_column(String(254), default="")
    password_enc: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    from_address: Mapped[str] = mapped_column(String(254), default="")
    from_name: Mapped[str] = mapped_column(String(120), default="")
    reply_to: Mapped[str] = mapped_column(String(254), default="")
    ca_certificates_pem: Mapped[str] = mapped_column(Text, default="")
    max_attempts: Mapped[int] = mapped_column(Integer, default=6)
    revision: Mapped[int] = mapped_column(Integer, default=1)


class MailTemplate(Base):
    """Override of a template shipped with the application."""

    __tablename__ = "mail_templates"
    key: Mapped[str] = mapped_column(String(32), primary_key=True)
    subject: Mapped[str] = mapped_column(String(200))
    body: Mapped[str] = mapped_column(Text)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class MailMessage(Base):
    __tablename__ = "mail_messages"
    id: Mapped[str] = mapped_column(String(48), primary_key=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(120), unique=True, nullable=True)
    template_key: Mapped[str] = mapped_column(String(32))
    recipient: Mapped[str] = mapped_column(String(254))
    user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    subject: Mapped[str] = mapped_column(String(300))
    body: Mapped[str] = mapped_column(Text)
    related_object: Mapped[str] = mapped_column(String(64), default="")
    status: Mapped[str] = mapped_column(String(12), default="pending", index=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    max_attempts: Mapped[int] = mapped_column(Integer, default=6)
    next_attempt_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    lease_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_error: Mapped[str] = mapped_column(String(300), default="")
    message_id: Mapped[str] = mapped_column(String(320))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, index=True)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
