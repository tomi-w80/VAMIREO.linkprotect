from datetime import UTC, timedelta

from cryptography.fernet import Fernet
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from .models import Audit, Link, Rule, now
from .security import create_id, decision, normalize_url, token_for, verify_token


def sessions(settings):
    engine = create_engine(settings.database_url, pool_pre_ping=True, hide_parameters=True)
    return sessionmaker(engine, expire_on_commit=False)


def register(db, settings, url):
    url, host = normalize_url(url)
    identifier = create_id()
    link = Link(
        id=identifier,
        host=host,
        scheme=url.split(":", 1)[0],
        ciphertext=Fernet(settings.encryption_key).encrypt(url.encode()),
        expires_at=now() + timedelta(hours=settings.ttl_hours),
        state="new",
    )
    db.add(link)
    db.commit()
    return settings.public_url + "/link#token=" + token_for(identifier, settings.signing_key)


def resolve(db, settings, token, lock=False):
    identifier = verify_token(token, settings.signing_key)
    if identifier is None:
        return None
    link = db.get(Link, identifier, with_for_update=lock)
    if not link:
        return None
    expires = link.expires_at
    if expires.tzinfo is None:  # SQLite test backend only
        expires = expires.replace(tzinfo=UTC)
    if expires <= now():
        return None
    return link


def status(db, link):
    rule = db.get(Rule, link.host)
    return decision(link.host, link.scheme, link.state, rule.action if rule else None)


def review(db, link):
    current = status(db, link)
    if current == "review":
        link.state = "requested"
        db.add(Audit(event="review_requested", subject=link.id))
        db.commit()
    return status(db, link)


def release(db, settings, link):
    if status(db, link) != "approved":
        return None
    url = Fernet(settings.encryption_key).decrypt(link.ciphertext).decode()
    url, host = normalize_url(url)
    if host != link.host or not url.startswith("https://"):
        return None
    link.opens += 1
    db.add(Audit(event="released", subject=link.id))
    db.commit()
    return url
