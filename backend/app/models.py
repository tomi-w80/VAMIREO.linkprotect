from datetime import datetime, timezone
from sqlalchemy import DateTime, String, LargeBinary, Integer
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

def now() -> datetime:
    return datetime.now(timezone.utc)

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

class Rule(Base):
    __tablename__ = "domain_rules"
    host: Mapped[str] = mapped_column(String(253), primary_key=True)
    action: Mapped[str] = mapped_column(String(5))

class Audit(Base):
    __tablename__ = "audit"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    event: Mapped[str] = mapped_column(String(32))
    subject: Mapped[str] = mapped_column(String(253))
    actor: Mapped[str | None] = mapped_column(String(48), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

# Sys accounts and domain-specific role separation. No AD account may have Sys rights.
from sqlalchemy import Boolean, ForeignKey, JSON, Text

class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String(48), primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(128))
    role: Mapped[str] = mapped_column(String(24), default="none")
    source: Mapped[str] = mapped_column(String(16), default="local")
    directory_id: Mapped[str | None] = mapped_column(String(36), unique=True, index=True, nullable=True)
    password_hash: Mapped[str] = mapped_column(Text)
    password_change_required: Mapped[bool] = mapped_column(Boolean, default=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    mfa_secret: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    mfa_step: Mapped[int | None] = mapped_column(Integer, nullable=True)
    recovery_hashes: Mapped[list[str]] = mapped_column(JSON, default=list)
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
