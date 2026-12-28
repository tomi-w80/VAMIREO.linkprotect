"""Server-side sessions adapted from VAMIREO.recruiting. Tokens never stored in plain text."""
import hashlib
import hmac
import secrets
from datetime import timedelta, timezone
from fastapi import HTTPException, Request, Response
from sqlalchemy import delete
from app.models import User, UserSession, now

COOKIE = "__Host-vamireo-linkprotect"

def aware(dt):
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)

def digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()

def csrf(key: bytes, token: str) -> str:
    return hmac.new(key, b"csrf-v1:" + token.encode(), hashlib.sha256).hexdigest()

def create(db, user: User, stage: str):
    token = secrets.token_urlsafe(32)
    current = now()
    active = stage == "active"
    sess = UserSession(token_hash=digest(token), user_id=user.id, stage=stage,
                       idle_until=current + timedelta(minutes=30 if active else 10),
                       absolute_until=current + timedelta(hours=10) if active else current + timedelta(minutes=10))
    db.add(sess)
    return token, sess

def set_cookie(response: Response, token: str):
    response.set_cookie(COOKIE, token, secure=True, httponly=True, samesite="strict", path="/")

def clear_cookie(response: Response):
    response.delete_cookie(COOKIE, secure=True, httponly=True, samesite="strict", path="/")

def revoke_all(db, user_id: str):
    db.execute(delete(UserSession).where(UserSession.user_id == user_id))

def load(db, request: Request, key: bytes, *, stages=("active",), mutation=False, lock=False):
    token = request.cookies.get(COOKIE, "")
    if len(token) != 43:
        raise HTTPException(401, "Bitte anmelden.")
    # Lock ordering: always user then session so role changes and MFA serialize.
    initial = db.get(UserSession, digest(token))
    if not initial:
        raise HTTPException(401, "Sitzung abgelaufen.")
    user = db.get(User, initial.user_id, with_for_update=lock, populate_existing=True)
    sess = db.get(UserSession, digest(token), with_for_update=lock, populate_existing=True)
    if not sess or not user or not user.active or user.source != "local":
        raise HTTPException(401, "Sitzung abgelaufen.")
    if aware(sess.idle_until) <= now() or aware(sess.absolute_until) <= now():
        raise HTTPException(401, "Sitzung abgelaufen.")
    if sess.stage not in stages:
        raise HTTPException(403, "Anmeldung noch nicht abgeschlossen.")
    if sess.stage == "active" and (not user.mfa_secret or user.password_change_required):
        raise HTTPException(403, "Anmeldung noch nicht abgeschlossen.")
    if mutation and not hmac.compare_digest(csrf(key, token), request.headers.get("X-CSRF-Token", "")):
        raise HTTPException(403, "Ungültiger Sitzungsschutz.")
    if sess.stage == "active" and aware(sess.idle_until) < min(now()+timedelta(minutes=29),aware(sess.absolute_until)):
        # update only while authenticated; no preauth extension
        sess.idle_until = min(now()+timedelta(minutes=30),aware(sess.absolute_until))
    return token, user, sess

def require(user: User, role: str):
    if user.role != role or user.source != "local":
        raise HTTPException(403, "Keine Berechtigung.")
