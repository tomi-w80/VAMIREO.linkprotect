"""Server-side sessions adapted from VAMIREO.recruiting. Tokens never stored in plain text."""

import hashlib
import hmac
import secrets
from datetime import UTC, timedelta

from fastapi import HTTPException, Request, Response
from sqlalchemy import delete

from app import settings_store
from app.models import User, UserSession, now

COOKIE = "__Host-vamireo-linkprotect"


def aware(dt):
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)


def digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def csrf(key: bytes, token: str) -> str:
    return hmac.new(key, b"csrf-v1:" + token.encode(), hashlib.sha256).hexdigest()


def create(db, user: User, stage: str, directory_revision=None, kerberos_revision=None):
    token = secrets.token_urlsafe(32)
    current = now()
    active = stage == "active"
    limits = settings_store.load(db)
    if active:
        user.last_login_at = current
    sess = UserSession(
        token_hash=digest(token),
        user_id=user.id,
        stage=stage,
        directory_revision=directory_revision,
        kerberos_revision=kerberos_revision,
        directory_checked_at=current if directory_revision is not None else None,
        idle_until=current + timedelta(minutes=limits.session_idle_minutes if active else 10),
        absolute_until=current + (timedelta(hours=limits.session_absolute_hours) if active else timedelta(minutes=10)),
    )
    db.add(sess)
    return token, sess


def set_cookie(response: Response, token: str):
    response.set_cookie(COOKIE, token, secure=True, httponly=True, samesite="strict", path="/")


def clear_cookie(response: Response):
    response.delete_cookie(COOKIE, secure=True, httponly=True, samesite="strict", path="/")


def revoke_all(db, user_id: str):
    db.execute(delete(UserSession).where(UserSession.user_id == user_id))


def load(
    db, request: Request, key: bytes, *, stages=("active",), mutation=False, lock=False, encryption_key=None, touch=True
):
    token = request.cookies.get(COOKIE, "")
    if len(token) != 43:
        raise HTTPException(401, "Bitte anmelden.")
    # Lock ordering: always user then session so role changes and MFA serialize.
    initial = db.get(UserSession, digest(token))
    if not initial:
        raise HTTPException(401, "Sitzung abgelaufen.")
    preliminary = db.get(User, initial.user_id)
    if preliminary and preliminary.source == "ad":
        lock = True
    user = db.get(User, initial.user_id, with_for_update=lock, populate_existing=True)
    sess = db.get(UserSession, digest(token), with_for_update=lock, populate_existing=True)
    if not sess or not user or not user.active or user.source not in ("local", "ad"):
        raise HTTPException(401, "Sitzung abgelaufen.")
    if aware(sess.idle_until) <= now() or aware(sess.absolute_until) <= now():
        raise HTTPException(401, "Sitzung abgelaufen.")
    if sess.stage not in stages:
        raise HTTPException(403, "Anmeldung noch nicht abgeschlossen.")
    if user.source == "local" and sess.stage == "active" and (not user.mfa_secret or user.password_change_required):
        raise HTTPException(403, "Anmeldung noch nicht abgeschlossen.")
    if mutation and not hmac.compare_digest(
        csrf(key, token).encode(), request.headers.get("X-CSRF-Token", "").encode()
    ):
        raise HTTPException(403, "Ungültiger Sitzungsschutz.")
    if user.source == "ad":
        if sess.stage != "active" or encryption_key is None:
            raise HTTPException(403, "Anmeldung nicht zulässig.")
        if sess.kerberos_revision is not None:
            from .accounts import audit
            from .kerberos import config

            cfg = config(db)
            if not cfg.enabled or cfg.revision != sess.kerberos_revision:
                db.delete(sess)
                audit(db, "windows_session_revoked", user.id, user.id)
                db.commit()
                raise HTTPException(401, "Windows-Sitzung nicht mehr gültig. Bitte erneut anmelden.")
        from .ldap_accounts import verify_session

        verify_session(db, user, sess, encryption_key)
    if touch and sess.stage == "active":
        # Only authenticated sessions are extended; written at most once a minute.
        idle = timedelta(minutes=settings_store.load(db).session_idle_minutes)
        limit = min(now() + idle, aware(sess.absolute_until))
        if abs(aware(sess.idle_until) - limit) > timedelta(minutes=1):
            sess.idle_until = limit
    return token, user, sess
