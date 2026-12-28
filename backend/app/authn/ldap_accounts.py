"""Directory identities and session revalidation; never adopt local accounts."""

import re
import uuid
from datetime import timedelta

from fastapi import HTTPException
from sqlalchemy import select

from app import authz
from app.models import User, now
from app.security import create_id

from . import accounts, ldap_config, sessions


def normalized(directory_user):
    name = directory_user.username.strip().lower()
    if not re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,63}", name):
        raise HTTPException(400, "AD-Benutzername wird nicht unterstützt.")
    try:
        guid = str(uuid.UUID(directory_user.directory_id))
    except (ValueError, TypeError):
        raise HTTPException(400, "Ungültige AD-Kennung.") from None
    display = (" ".join([directory_user.first_name, directory_user.last_name]).strip() or name)[:128]
    return guid, name, display


def get_or_create(db, directory_user):
    guid, name, display = normalized(directory_user)
    user = db.scalar(select(User).where(User.directory_id == guid).with_for_update())
    same_name = db.scalar(select(User).where(User.username == name))
    if same_name and (not user or same_name.id != user.id):
        raise HTTPException(409, "Kontoname bereits vergeben. Keine automatische Übernahme.")
    if user:
        if user.source != "ad" or authz.is_sys(db, user) or not user.active:
            raise HTTPException(403, "Anmeldung nicht möglich.")
        user.username = name
        user.display_name = display
        user.email = accounts.clean_email(directory_user.email)
        return user, False
    user = User(
        id=create_id(),
        username=name,
        display_name=display,
        email=accounts.clean_email(directory_user.email),
        source="ad",
        directory_id=guid,
        role="none",
        password_hash="",
        password_change_required=False,
        active=True,
        recovery_hashes=[],
        mail_prefs={},
    )
    db.add(user)
    db.flush()
    return user, True


def verify_session(db, user, sess, encryption_key):
    # Every authenticated request observes current config. Changed/disabled config invalidates prior sessions.
    cfg = ldap_config.get_config(db)
    if not cfg.enabled or sess.directory_revision != cfg.revision or not user.directory_id or authz.is_sys(db, user):
        invalidate(db, user, "ad_session_revoked")
    if sess.directory_checked_at and sessions.aware(sess.directory_checked_at) > now() - timedelta(minutes=15):
        return
    try:
        result = ldap_config.directory(cfg, encryption_key).revalidate(user.directory_id)
    except Exception:
        # Fail closed on network, TLS or directory failures. Never log exception details/secrets.
        invalidate(db, user, "ad_session_unverified")
    if result.status != "ok" or result.user is None:
        invalidate(db, user, "ad_session_revoked")
    guid, name, display = normalized(result.user)
    if guid != user.directory_id:
        invalidate(db, user, "ad_session_revoked")
    other = db.scalar(select(User.id).where(User.username == name, User.id != user.id))
    if other:
        invalidate(db, user, "ad_session_revoked")
    # Guard against a concurrent config save during the directory check.
    current = ldap_config.get_config(db)
    if not current.enabled or current.revision != sess.directory_revision:
        invalidate(db, user, "ad_session_revoked")
    user.username = name
    user.display_name = display
    user.email = accounts.clean_email(result.user.email)
    sess.directory_checked_at = now()


def invalidate(db, user, event):
    sessions.revoke_all(db, user.id)
    accounts.audit(db, event, user.id, user.id)
    db.commit()
    raise HTTPException(401, "AD-Sitzung nicht mehr gültig. Bitte erneut anmelden.")
