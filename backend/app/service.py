"""Link registration, status, review and release. Every release is decided here, at the moment of use."""

import hashlib
import hmac
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from cryptography.fernet import Fernet
from sqlalchemy import and_, case, create_engine, delete, or_, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import sessionmaker

from app import notify, settings_store
from app.authn.accounts import audit
from app.authn.sessions import aware

from .models import DailyStat, Link, LinkRequest, Rule, UrlDecision, User, now
from .security import create_id, normalize_url, token_for, verify_token

LOCAL = ZoneInfo("Europe/Berlin")
STATUSES = ("review", "requested", "approved", "blocked")


def sessions(settings):
    engine = create_engine(settings.database_url, pool_pre_ping=True, hide_parameters=True)
    return sessionmaker(engine, expire_on_commit=False)


def defang(value: str) -> str:
    return value.replace("https://", "hxxps://").replace("http://", "hxxp://").replace(".", "[.]")


def url_hash(settings, url: str) -> str:
    return hmac.new(settings.signing_key, b"url-v1:" + url.encode(), hashlib.sha256).hexdigest()


def count(db, metric: str, amount: int = 1) -> None:
    """Daily counter without personal or link data."""
    day = now().astimezone(LOCAL).date()
    insert = pg_insert if db.get_bind().dialect.name == "postgresql" else sqlite_insert
    db.execute(
        insert(DailyStat)
        .values(day=day, metric=metric, count=amount)
        .on_conflict_do_update(index_elements=["day", "metric"], set_={"count": DailyStat.count + amount})
    )


def active(column, current: datetime):
    return or_(column.is_(None), column > current)


def with_status(current: datetime):
    """`SELECT links, status`. Deny always wins, plain HTTP is never released, unknown stays locked."""
    status = case(
        (or_(Link.state == "denied", UrlDecision.action == "deny", Rule.action == "deny"), "blocked"),
        (Link.scheme != "https", "blocked"),
        (or_(Link.state == "approved", UrlDecision.action == "allow", Rule.action == "allow"), "approved"),
        (Link.state == "requested", "requested"),
        else_="review",
    ).label("status")
    query = (
        select(Link, status)
        .outerjoin(Rule, and_(Rule.host == Link.host, active(Rule.expires_at, current)))
        .outerjoin(UrlDecision, and_(UrlDecision.url_hash == Link.url_hash, active(UrlDecision.expires_at, current)))
        .where(Link.expires_at > current)
    )
    return query, status


def status(db, link: Link) -> str:
    query, _ = with_status(now())
    row = db.execute(query.where(Link.id == link.id)).first()
    return row.status if row and row.status in STATUSES else "blocked"


def register(db, settings, urls: list[str]) -> list[str | None]:
    """One portal address per link; None where the target is not supported."""
    expires = now() + timedelta(days=settings_store.load(db).link_ttl_days)
    result: list[str | None] = []
    for raw in urls:
        try:
            url, host = normalize_url(raw)
        except ValueError:
            result.append(None)
            continue
        identifier = create_id()
        db.add(
            Link(
                id=identifier,
                host=host,
                scheme=url.split(":", 1)[0],
                ciphertext=Fernet(settings.encryption_key).encrypt(url.encode()),
                url_hash=url_hash(settings, url),
                expires_at=expires,
                state="new",
            )
        )
        result.append(portal_url(settings, identifier))
    registered = sum(link is not None for link in result)
    if registered:
        count(db, "registered", registered)
    db.commit()
    return result


def portal_url(settings, link_id: str) -> str:
    return settings.public_url + "/link#token=" + token_for(link_id, settings.signing_key)


def resolve(db, settings, token, lock=False):
    identifier = verify_token(token, settings.signing_key)
    return available(db, identifier, lock) if identifier else None


def available(db, link_id: str, lock=False) -> Link | None:
    link = db.get(Link, link_id, with_for_update=lock, populate_existing=lock)
    return link if link and aware(link.expires_at) > now() else None


def target(settings, link: Link) -> str:
    return Fernet(settings.encryption_key).decrypt(link.ciphertext).decode()


def fingerprint(settings, link: Link) -> str:
    if not link.url_hash:  # references created before 0.3.0
        link.url_hash = url_hash(settings, target(settings, link))
    return link.url_hash


def remember_requester(db, link: Link, user: User) -> None:
    if not db.get(LinkRequest, (link.id, user.id)):
        db.add(LinkRequest(link_id=link.id, user_id=user.id))


def review(db, settings, link: Link, user: User | None = None) -> str:
    current = status(db, link)
    if user and current in ("review", "requested"):
        remember_requester(db, link, user)
    if current == "review":
        digest = fingerprint(settings, link)
        known = db.scalar(select(Link.id).where(Link.url_hash == digest, Link.state == "requested").limit(1))
        link.state = "requested"
        link.requested_at = now()
        audit(db, "review_requested", link.id, user.id if user else None, area="work")
        count(db, "requested")
        if not known:
            for reviewer in notify.holders(db, "link.decide"):
                notify.notify(
                    db,
                    settings.public_url,
                    reviewer,
                    "review_requested",
                    f"Freigabe angefragt: {defang(link.host)}",
                    "/app/links?status=requested",
                    related=link.id,
                )
    db.commit()
    return status(db, link)


def decide(db, settings, link: Link, action: str, actor: str | None, *, days: int | None = None, note="") -> str:
    """Decision for this URL. Approvals are always limited in time; it applies to all references."""
    if action == "allow" and link.scheme != "https":
        raise ValueError("Nur HTTPS-Links sind freigabefähig.")
    rule = db.scalar(select(Rule).where(Rule.host == link.host, active(Rule.expires_at, now())))
    if action == "allow" and rule and rule.action == "deny":
        raise ValueError("Diese Domain ist per Regel gesperrt. Bitte zuerst die Regel ändern.")
    limits = settings_store.load(db)
    if action == "allow":
        days = days or min(limits.approval_default_days, limits.approval_max_days)
        if days > limits.approval_max_days:
            raise ValueError(f"Freigaben sind höchstens {limits.approval_max_days} Tage gültig.")
    digest = fingerprint(settings, link)
    db.flush()
    db.merge(
        UrlDecision(
            url_hash=digest,
            host=link.host,
            action=action,
            note=note.strip(),
            expires_at=now() + timedelta(days=days) if days else None,
            decided_by=actor,
            created_at=now(),
        )
    )
    waiting = (
        select(LinkRequest.user_id)
        .join(Link, Link.id == LinkRequest.link_id)
        .where(Link.url_hash == digest, Link.state == "requested")
    )
    requesters = list(db.scalars(select(User).where(User.id.in_(waiting), User.active.is_(True)).order_by(User.id)))
    db.execute(update(Link).where(Link.url_hash == digest).values(state="new"))
    db.flush()
    db.refresh(link)
    audit(
        db,
        "link_approve" if action == "allow" else "link_deny",
        link.id,
        actor,
        {"tage": days} if days else None,
        "work",
    )
    count(db, "approved" if action == "allow" else "denied")
    result = status(db, link)
    word = "freigegeben" if result == "approved" else "gesperrt"
    for user in requesters:
        notify.notify(
            db,
            settings.public_url,
            user,
            "review_decided",
            f"Ihre Anfrage zu {defang(link.host)} wurde {word}.",
            "/app/anfragen",
            {"entscheidung": word},
            link.id,
        )
    return result


def revoke(db, digest: str, actor: str | None) -> bool:
    decision = db.get(UrlDecision, digest, with_for_update=True)
    if not decision:
        return False
    audit(db, "decision_revoked", decision.host, actor, {"entscheidung": decision.action}, "work")
    db.delete(decision)
    db.execute(update(Link).where(Link.url_hash == digest).values(state="new"))
    return True


def release(db, settings, link):
    if status(db, link) != "approved":
        return None
    url, host = normalize_url(target(settings, link))
    if host != link.host or not url.startswith("https://"):
        return None
    link.opens += 1
    audit(db, "released", link.id, area="work")
    count(db, "released")
    db.commit()
    return url


def purge(db) -> dict[str, int]:
    """Deletes expired links and decisions. Requests disappear together with their link."""
    current = now()
    removed = {}
    for name, statement in (
        ("links", delete(Link).where(Link.expires_at <= current)),
        ("decisions", delete(UrlDecision).where(UrlDecision.expires_at <= current)),
        ("rules", delete(Rule).where(Rule.expires_at <= current)),
    ):
        removed[name] = db.execute(statement).rowcount
    return removed
