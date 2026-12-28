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
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
