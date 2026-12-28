"""Authenticated administration and separate reviewer endpoints."""

import base64
import hashlib
from typing import Literal

from cryptography.fernet import Fernet
from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import Response as BinaryResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from starlette.concurrency import run_in_threadpool

from app import service
from app.authn import accounts, kerberos, ldap_accounts, ldap_config, mfa, sessions, throttle
from app.authn.directory import AuthRejected
from app.authn.ldap_config import LdapForm
from app.authn.passwords import hash_password, policy_violations, verify_password
from app.branding import MAX_LOGO, MalwareFound, ScanUnavailable, clean_image, scan
from app.models import Audit, Link, Organization, User, UserSession, now


class Login(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=256)


class PasswordChange(BaseModel):
    current: str = Field(min_length=1, max_length=256)
    password: str = Field(min_length=12, max_length=256)


class Code(BaseModel):
    code: str = Field(min_length=1, max_length=64)


class CreateUser(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    display_name: str = Field(min_length=1, max_length=128)
    password: str = Field(min_length=12, max_length=256)


class ChangeUser(BaseModel):
    role: Literal["none", "sys_admin", "reviewer"]
    active: bool


class OrgForm(BaseModel):
    name: str = Field(max_length=200)
    short_name: str = Field(max_length=80)
    address: str = Field(max_length=300)
    phone: str = Field(max_length=64)
    email: str = Field(max_length=200)
    website: str = Field(max_length=300)


class DirectorySelection(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    copy_from: str | None = Field(default=None, max_length=48)


class ConvertAccount(BaseModel):
    confirm_username: str = Field(min_length=1, max_length=64)


class LinkDecision(BaseModel):
    decision: Literal["approve", "deny"]


STAGES = ("password_change", "mfa_setup", "mfa_verify", "active")


def router(settings, factory, version):
    api = APIRouter()
    key = settings.signing_key

    def origin(request):
        if request.headers.get("Origin") != settings.public_url:
            raise HTTPException(403, "Ungültige Herkunft der Anfrage.")

    def rate(db, request, username, scope):
        # Behind nginx all connections currently share proxy IP. Per-account bucket is independent.
        throttle.attempt(db, key, scope + "-source", request.client.host if request.client else "unknown", 60)
        throttle.attempt(db, key, scope + "-account", username.lower(), 8)

    def state(token, user, sess):
        return {
            "stage": sess.stage,
            "user": accounts.public(user),
            "csrf": sessions.csrf(key, token),
            "auth_method": "kerberos"
            if sess.kerberos_revision is not None
            else "ldap"
            if user.source == "ad"
            else "local",
            "permissions": accounts.ROLES.get(user.role, accounts.ROLES["none"])["permissions"]
            if sess.stage == "active"
            else [],
        }

    def protect(db, request, role=None, mutation=False, stages=("active",), lock=False, touch=True):
        if mutation:
            origin(request)
        token, user, sess = sessions.load(
            db,
            request,
            key,
            stages=stages,
            mutation=mutation,
            lock=lock or mutation,
            encryption_key=settings.encryption_key,
            touch=touch,
        )
        if role:
            sessions.require(user, role)
        return token, user, sess

    def rotate(db, response, user, sess, stage):
        db.delete(sess)
        token, new = sessions.create(db, user, stage)
        db.flush()
        sessions.set_cookie(response, token)
        return state(token, user, new)

    @api.post("/api/auth/login")
    def login(body: Login, request: Request, response: Response):
        origin(request)
        if request.headers.get("X-VAMIREO-Login") != "1":
            raise HTTPException(403, "Ungültige Anmeldung.")
        username = body.username.strip().lower()
        with factory() as db:
            rate(db, request, username, "login")
            user = db.scalar(select(User).where(User.username == username).with_for_update())
            directory_revision = None
            if user and user.source == "local":
                # Never try LDAP for a local name, even after a failed password.
                valid = verify_password(user.password_hash, body.password)
                if not valid or not user.active:
                    accounts.audit(db, "local_login_failed", user.id)
                    db.commit()
                    raise HTTPException(401, "Anmeldung fehlgeschlagen.")
                stage = (
                    "password_change"
                    if user.password_change_required
                    else "mfa_verify"
                    if user.mfa_secret
                    else "mfa_setup"
                )
            else:
                cfg = ldap_config.get_config(db)
                revision = cfg.revision
                if not cfg.enabled or (user and (not user.active or user.role == "sys_admin" or user.source != "ad")):
                    verify_password(None, body.password)
                    accounts.audit(db, "ldap_login_failed", user.id if user else "unknown")
                    db.commit()
                    raise HTTPException(401, "Anmeldung fehlgeschlagen.")
                try:
                    directory_user = ldap_config.directory(cfg, settings.encryption_key).authenticate(
                        username, body.password
                    )
                except AuthRejected as exc:
                    accounts.audit(db, "ldap_login_failed", user.id if user else "unknown")
                    db.commit()
                    msg = (
                        "Keine Mitgliedschaft in der AD-Zugangsgruppe."
                        if exc.code == "not_in_group"
                        else "Anmeldung fehlgeschlagen."
                    )
                    raise HTTPException(401, msg) from None
                except Exception:
                    accounts.audit(db, "ldap_unavailable", user.id if user else "unknown")
                    db.commit()
                    raise HTTPException(
                        503, "AD-Anmeldung derzeit nicht verfügbar. Lokale Konten bleiben nutzbar."
                    ) from None
                cfg = ldap_config.get_config(db)
                if not cfg.enabled or cfg.revision != revision:
                    raise HTTPException(409, "AD-Konfiguration geändert. Bitte erneut anmelden.")
                try:
                    user, created = ldap_accounts.get_or_create(db, directory_user)
                    if created:
                        accounts.audit(db, "ad_user_created", user.id, user.id)
                except IntegrityError:
                    db.rollback()
                    raise HTTPException(409, "Kontozuordnung nicht möglich. Bitte erneut anmelden.") from None
                directory_revision = revision
                stage = "active"
            # Drop prior partial sessions; active sessions unaffected.
            old = db.get(UserSession, sessions.digest(request.cookies.get(sessions.COOKIE, "")))
            if old:
                db.delete(old)
            token, sess = sessions.create(db, user, stage, directory_revision)
            accounts.audit(db, "ldap_login_success" if user.source == "ad" else "password_verified", user.id, user.id)
            db.commit()
            sessions.set_cookie(response, token)
            return state(token, user, sess)

    @api.get("/api/auth/windows/status")
    def windows_status():
        with factory() as db:
            cfg = kerberos.config(db)
            active = cfg.enabled and kerberos.inspect(cfg, settings.public_url, ldap_config.get_config(db))["active"]
            return {"enabled": bool(active), "auto_login": bool(active and cfg.auto_login)}

    @api.post("/api/auth/windows")
    def windows_login(request: Request, response: Response):
        origin(request)
        if request.headers.get("X-VAMIREO-Login") != "1":
            raise HTTPException(400, "Ungültige Anmeldung.")
        with factory() as db:
            cfg = kerberos.config(db)
            ldap = ldap_config.get_config(db)
            info = kerberos.inspect(cfg, settings.public_url, ldap) if cfg.enabled else {"active": False}
            if not info["active"]:
                raise HTTPException(404, "Windows-Anmeldung nicht eingerichtet.")
            realm, revision, ldap_revision = cfg.realm, cfg.revision, ldap.revision
            auth = request.headers.get("Authorization")
            # A challenge is not a failed credential. Independently limit both phases.
            throttle.attempt(
                db,
                key,
                "windows-token" if auth else "windows-challenge",
                request.client.host if request.client else "unknown",
                120,
            )
            if not auth:
                raise HTTPException(401, "Windows-Anmeldung erforderlich.", headers={"WWW-Authenticate": "Negotiate"})

            def fail(subject="unknown"):
                accounts.audit(db, "windows_login_failed", subject)
                db.commit()
                raise HTTPException(401, "Windows-Anmeldung fehlgeschlagen. Bitte normal anmelden.")

            try:
                raw = kerberos.decode_token(auth)
                username, output = kerberos.accept(raw, info["service_principal"], realm)
            except Exception:
                # Do not log headers, tickets, native exceptions or principal names.
                fail()
            if not kerberos.register(db, raw):
                fail()
            throttle.attempt(db, key, "windows-account", username, 8)
            existing = db.scalar(select(User).where(User.username == username).with_for_update())
            if existing and (existing.source != "ad" or not existing.active or existing.role == "sys_admin"):
                fail(existing.id)
            try:
                directory_user, status, member = ldap_config.directory(ldap, settings.encryption_key).lookup(username)
            except AuthRejected:
                fail(existing.id if existing else "unknown")
            except Exception:
                accounts.audit(db, "windows_login_failed", existing.id if existing else "unknown")
                db.commit()
                raise HTTPException(503, "AD-Anmeldung derzeit nicht verfügbar.") from None
            if status != "ok" or not member or directory_user.username.lower() != username:
                fail(existing.id if existing else "unknown")
            cfg, ldap_current = kerberos.config(db), ldap_config.get_config(db)
            if (
                not cfg.enabled
                or cfg.revision != revision
                or not ldap_current.enabled
                or ldap_current.revision != ldap_revision
            ):
                raise HTTPException(409, "Anmeldekonfiguration geändert. Bitte erneut anmelden.")
            try:
                user, created = ldap_accounts.get_or_create(db, directory_user)
                if created:
                    accounts.audit(db, "ad_user_created", user.id, user.id)
            except (HTTPException, IntegrityError):
                db.rollback()
                fail()
            old = db.get(UserSession, sessions.digest(request.cookies.get(sessions.COOKIE, "")))
            if old:
                db.delete(old)
            token, sess = sessions.create(db, user, "active", ldap_revision, revision)
            accounts.audit(db, "windows_login_success", user.id, user.id)
            db.commit()
            if output:
                response.headers["WWW-Authenticate"] = "Negotiate " + base64.b64encode(output).decode("ascii")
            sessions.set_cookie(response, token)
            return state(token, user, sess)

    @api.get("/api/auth/session")
    def get_session(request: Request, check: bool = False):
        with factory() as db:
            token, user, sess = protect(db, request, stages=STAGES, touch=not check)
            db.commit()
            return state(token, user, sess)

    @api.post("/api/auth/password")
    def change_password(body: PasswordChange, request: Request, response: Response):
        origin(request)
        with factory() as db:
            _, user, _ = protect(db, request, stages=("password_change", "active"))
            if user.source != "local":
                raise HTTPException(403, "AD-Passwörter werden ausschließlich im AD verwaltet.")
            ident = user.id
        with factory() as db:
            rate(db, request, ident, "password_change")
        with factory() as db:
            token, user, sess = protect(db, request, mutation=True, stages=("password_change", "active"))
            if user.source != "local":
                raise HTTPException(403, "AD-Passwörter werden ausschließlich im AD verwaltet.")
            if not verify_password(user.password_hash, body.current):
                raise HTTPException(400, "Aktuelles Passwort ist falsch.")
            violations = policy_violations(body.password, user.username)
            if violations or body.current == body.password:
                raise HTTPException(400, " ".join(violations) or "Neues Passwort muss sich unterscheiden.")
            user.password_hash = hash_password(body.password)
            user.password_change_required = False
            # Revoke every session, including this one, then issue a new preauth.
            sessions.revoke_all(db, user.id)
            token, new = sessions.create(db, user, "mfa_verify" if user.mfa_secret else "mfa_setup")
            accounts.audit(db, "password_changed", user.id, user.id)
            db.commit()
            sessions.set_cookie(response, token)
            return state(token, user, new)

    @api.post("/api/auth/mfa/setup")
    def setup_mfa(request: Request):
        with factory() as db:
            token, user, sess = protect(db, request, mutation=True, stages=("mfa_setup",))
            if user.mfa_secret:
                raise HTTPException(409, "Zwei-Faktor ist bereits eingerichtet.")
            if not sess.pending_mfa:
                sess.pending_mfa = mfa.encrypt(mfa.make_secret(), settings.encryption_key)
            secret = mfa.decrypt(sess.pending_mfa, settings.encryption_key)
            db.commit()
            # Provisioning secret is intentionally shown only in this short-lived setup flow.
            return {"manual_key": secret}

    @api.get("/api/auth/mfa/qr")
    def qr(request: Request):
        with factory() as db:
            _, user, sess = protect(db, request, stages=("mfa_setup",))
            if not sess.pending_mfa:
                raise HTTPException(404, "Einrichtung nicht gestartet.")
            return BinaryResponse(
                mfa.provisioning_png(user.username, mfa.decrypt(sess.pending_mfa, settings.encryption_key)),
                media_type="image/png",
            )

    def verify_step(body, request, response, setup: bool):
        origin(request)
        stage = "mfa_setup" if setup else "mfa_verify"
        # Counters are committed separately before locking the actual account/session.
        with factory() as db:
            _, user, _ = protect(db, request, stages=(stage,))
            ident = user.id
        with factory() as db:
            rate(db, request, ident, "mfa")
        with factory() as db:
            token, user, sess = protect(db, request, mutation=True, stages=(stage,))
            blob = sess.pending_mfa if setup else user.mfa_secret
            if not blob or (setup and user.mfa_secret):
                raise HTTPException(409, "Zwei-Faktor-Einrichtung nicht verfügbar.")
            secret = mfa.decrypt(blob, settings.encryption_key)
            if not mfa.verify_code(secret, body.code, user):
                if setup or not mfa.consume_recovery(user, key, body.code):
                    accounts.audit(db, "mfa_failed", user.id, user.id)
                    db.commit()
                    raise HTTPException(401, "Code ungültig oder bereits verwendet.")
            codes: list[str] = []
            if setup:
                user.mfa_secret = blob
                codes, user.recovery_hashes = mfa.recovery_codes(key)
            result = rotate(db, response, user, sess, "active")
            if setup:
                accounts.audit(db, "mfa_enrolled", user.id, user.id)
            accounts.audit(db, "local_login_success", user.id, user.id)
            db.commit()
            if setup:
                result["recovery_codes"] = codes
            return result

    @api.post("/api/auth/mfa/confirm")
    def confirm(body: Code, request: Request, response: Response):
        return verify_step(body, request, response, True)

    @api.post("/api/auth/mfa/verify")
    def verify(body: Code, request: Request, response: Response):
        return verify_step(body, request, response, False)

    @api.post("/api/auth/logout")
    def logout(request: Request, response: Response):
        with factory() as db:
            _, user, sess = protect(db, request, mutation=True, stages=STAGES)
            db.delete(sess)
            accounts.audit(db, "logout", user.id, user.id)
            db.commit()
            sessions.clear_cookie(response)
            return {"ok": True}

    def org(db, lock=False):
        o = db.get(Organization, 1, with_for_update=lock)
        if not o:
            o = Organization(id=1, name="", short_name="", address="", phone="", email="", website="")
            db.add(o)
            db.flush()
        return o

    @api.get("/api/branding")
    def get_branding():
        with factory() as db:
            o = db.get(Organization, 1)
            return {
                "name": o.name if o else "",
                "short_name": o.short_name if o else "",
                "has_logo": bool(o and o.logo),
                "logo_version": hashlib.sha256(o.logo).hexdigest()[:16] if o and o.logo else "",
            }

    @api.get("/api/branding/logo")
    def get_logo():
        with factory() as db:
            o = db.get(Organization, 1)
            if not o or not o.logo:
                raise HTTPException(404, "Kein eigenes Logo.")
            return BinaryResponse(o.logo, media_type="image/png")

    @api.get("/api/sys/organization")
    def read_org(request: Request):
        with factory() as db:
            protect(db, request, role="sys_admin")
            o = org(db)
            result = {k: getattr(o, k) for k in OrgForm.model_fields}
            db.commit()
            return {**result, "has_logo": bool(o.logo)}

    @api.put("/api/sys/organization")
    def write_org(body: OrgForm, request: Request):
        with factory() as db:
            _, user, _ = protect(db, request, role="sys_admin", mutation=True)
            o = org(db, True)
            if body.website and not body.website.startswith("https://"):
                raise HTTPException(400, "Website muss mit https:// beginnen.")
            for k, v in body.model_dump().items():
                setattr(o, k, v.strip())
            accounts.audit(db, "organization_updated", "organization", user.id)
            db.commit()
            return {"ok": True}

    @api.put("/api/sys/organization/logo")
    async def upload_logo(request: Request):
        with factory() as db:
            protect(db, request, role="sys_admin", mutation=True)
        data = bytearray()
        async for part in request.stream():
            if len(data) + len(part) > MAX_LOGO:
                raise HTTPException(413, "Das Logo darf höchstens 1 MB groß sein.")
            data.extend(part)
        try:
            await run_in_threadpool(scan, bytes(data))
            logo = await run_in_threadpool(clean_image, bytes(data))
        except MalwareFound:
            raise HTTPException(400, "Datei wurde als schädlich erkannt.") from None
        except ScanUnavailable:
            raise HTTPException(503, "Virenprüfung nicht verfügbar. Logo wurde nicht geändert.") from None
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from None
        with factory() as db:
            _, user, _ = protect(db, request, role="sys_admin", mutation=True)
            o = org(db, True)
            o.logo = logo
            accounts.audit(db, "logo_changed", "organization", user.id)
            db.commit()
        return {"ok": True}

    @api.delete("/api/sys/organization/logo")
    def delete_logo(request: Request):
        with factory() as db:
            _, user, _ = protect(db, request, role="sys_admin", mutation=True)
            org(db, True).logo = None
            accounts.audit(db, "logo_reset", "organization", user.id)
            db.commit()
        return {"ok": True}

    @api.get("/api/sys/users")
    def users(request: Request):
        with factory() as db:
            protect(db, request, role="sys_admin")
            result = [accounts.public(u) for u in db.scalars(select(User).order_by(User.username).limit(500))]
            db.commit()
            return result

    @api.post("/api/sys/users", status_code=201)
    def create_user(body: CreateUser, request: Request):
        with factory() as db:
            _, actor, _ = protect(db, request, role="sys_admin", mutation=True)
            try:
                user = accounts.new_user(body.username, body.display_name, body.password)
                db.add(user)
                accounts.audit(db, "user_created", user.id, actor.id)
                db.commit()
            except ValueError as exc:
                raise HTTPException(400, str(exc)) from None
            except IntegrityError:
                raise HTTPException(409, "Benutzername bereits vergeben.") from None
            return accounts.public(user)

    @api.put("/api/sys/users/{user_id}")
    def change_user(user_id: str, body: ChangeUser, request: Request):
        with factory() as db:
            _, actor, _ = protect(db, request, role="sys_admin", mutation=True)
            if user_id == actor.id:
                raise HTTPException(403, "Eigene Rechte und Sperrstatus können nicht geändert werden.")
            user = db.get(User, user_id, with_for_update=True)
            if not user:
                raise HTTPException(404, "Benutzer nicht vorhanden.")
            if user.source != "local" and body.role == "sys_admin":
                raise HTTPException(400, "Sys-Rechte nur für lokale Konten.")
            user.role = body.role
            user.active = body.active
            sessions.revoke_all(db, user.id)
            accounts.audit(db, "user_access_changed", user.id, actor.id)
            db.commit()
            return accounts.public(user)

    @api.get("/api/sys/ldap")
    def ldap_read(request: Request):
        with factory() as db:
            protect(db, request, role="sys_admin")
            result = ldap_config.public(ldap_config.get_config(db))
            db.commit()
            return result

    @api.put("/api/sys/ldap")
    def ldap_write(body: LdapForm, request: Request):
        with factory() as db:
            _, actor, _ = protect(db, request, role="sys_admin", mutation=True)
            old = ldap_config.get_config(db, True)
            if old.revision != body.revision:
                raise HTTPException(409, "Konfiguration wurde zwischenzeitlich geändert. Bitte neu laden.")
            try:
                new = ldap_config.candidate(body, old, settings.encryption_key)
            except ValueError as exc:
                raise HTTPException(400, str(exc)) from None
            new.revision = old.revision + 1
            db.merge(new)
            accounts.audit(db, "ldap_config_updated", "ldap", actor.id)
            db.commit()
            return ldap_config.public(new)

    @api.get("/api/sys/kerberos")
    def windows_read(request: Request):
        with factory() as db:
            protect(db, request, role="sys_admin")
            result = kerberos.inspect(kerberos.config(db), settings.public_url, ldap_config.get_config(db))
            db.commit()
            return result

    @api.put("/api/sys/kerberos")
    def windows_write(body: kerberos.KerberosForm, request: Request):
        with factory() as db:
            _, actor, _ = protect(db, request, role="sys_admin", mutation=True)
            old = kerberos.config(db, True)
            if old.revision != body.revision:
                raise HTTPException(409, "Konfiguration wurde zwischenzeitlich geändert. Bitte neu laden.")
            realm = body.realm.strip().upper()
            if realm and not kerberos.fqdn(realm):
                raise HTTPException(400, "Gültigen, vollqualifizierten Kerberos-Realm eingeben.")
            from app.models import KerberosConfig

            new = KerberosConfig(
                id=1, enabled=body.enabled, realm=realm, auto_login=body.auto_login, revision=old.revision + 1
            )
            info = kerberos.inspect(new, settings.public_url, ldap_config.get_config(db))
            if body.enabled and info["problems"]:
                raise HTTPException(400, " ".join(info["problems"]))
            db.merge(new)
            accounts.audit(db, "windows_config_updated", "kerberos", actor.id)
            db.commit()
            return info

    @api.post("/api/sys/ldap/test")
    def ldap_test(body: LdapForm, request: Request):
        with factory() as db:
            _, actor, _ = protect(db, request, role="sys_admin", mutation=True)
            try:
                new = ldap_config.candidate(
                    body, ldap_config.get_config(db), settings.encryption_key, require_complete=True
                )
            except ValueError as exc:
                raise HTTPException(400, str(exc)) from None
            try:
                result = ldap_config.directory(new, settings.encryption_key, require_enabled=False).test_connection()
            except Exception as exc:
                accounts.audit(db, "ldap_test_failed", "ldap", actor.id)
                db.commit()
                raise HTTPException(400, ldap_config.error_message(exc)) from None
            accounts.audit(db, "ldap_test_success", "ldap", actor.id)
            db.commit()
            return result

    def lookup_ad(db, username):
        cfg = ldap_config.get_config(db)
        revision = cfg.revision
        try:
            directory_user, status, member = ldap_config.directory(cfg, settings.encryption_key).lookup(
                username.strip().lower()
            )
        except AuthRejected:
            raise HTTPException(404, "AD-Konto nicht gefunden.") from None
        except Exception as exc:
            raise HTTPException(503, ldap_config.error_message(exc)) from None
        if status != "ok" or not member:
            raise HTTPException(400, "AD-Konto ist gesperrt, abgelaufen oder nicht Mitglied der Zugangsgruppe.")
        current = ldap_config.get_config(db)
        if current.revision != revision or not current.enabled:
            raise HTTPException(409, "AD-Konfiguration geändert. Bitte erneut versuchen.")
        return directory_user

    @api.post("/api/sys/ldap/import", status_code=201)
    def import_ad(body: DirectorySelection, request: Request):
        with factory() as db:
            _, actor, _ = protect(db, request, role="sys_admin", mutation=True)
            directory_user = lookup_ad(db, body.username)
            try:
                user, created = ldap_accounts.get_or_create(db, directory_user)
                if not created:
                    raise HTTPException(409, "AD-Konto bereits vorhanden.")
                if body.copy_from:
                    template = db.get(User, body.copy_from)
                    if not template or template.role not in ("reviewer", "none"):
                        raise HTTPException(400, "Nur fachliche Rollen können kopiert werden.")
                    user.role = template.role
                accounts.audit(db, "ad_user_imported", user.id, actor.id)
                if body.copy_from:
                    accounts.audit(db, "user_access_changed", user.id, actor.id)
                db.commit()
            except IntegrityError:
                db.rollback()
                raise HTTPException(409, "Kontoname oder AD-Kennung bereits vergeben.") from None
            return accounts.public(user)

    @api.post("/api/sys/users/{user_id}/convert-ad")
    def convert_ad(user_id: str, body: ConvertAccount, request: Request):
        with factory() as db:
            _, actor, _ = protect(db, request, role="sys_admin", mutation=True)
            user = db.get(User, user_id, with_for_update=True)
            if not user:
                raise HTTPException(404, "Benutzer nicht vorhanden.")
            if user.id == actor.id or user.source != "local" or user.role == "sys_admin":
                raise HTTPException(403, "Sys-Administratoren und AD-Konten können nicht umgestellt werden.")
            if body.confirm_username != user.username:
                raise HTTPException(400, "Benutzername zur Bestätigung stimmt nicht überein.")
            directory_user = lookup_ad(db, user.username)
            guid, name, display = ldap_accounts.normalized(directory_user)
            if name != user.username or db.scalar(select(User.id).where(User.directory_id == guid)):
                raise HTTPException(409, "AD-Konto stimmt nicht eindeutig überein.")
            user.source = "ad"
            user.directory_id = guid
            user.display_name = display
            user.password_hash = ""
            user.password_change_required = False
            user.mfa_secret = None
            user.mfa_step = None
            user.recovery_hashes = []
            user.role = "none"
            sessions.revoke_all(db, user.id)
            accounts.audit(db, "ad_user_converted", user.id, actor.id)
            try:
                db.commit()
            except IntegrityError:
                db.rollback()
                raise HTTPException(409, "AD-Kennung bereits vergeben.") from None
            return accounts.public(user)

    @api.get("/api/sys/roles")
    def roles(request: Request):
        with factory() as db:
            protect(db, request, role="sys_admin")
            db.commit()
            return [{"id": k, **v} for k, v in accounts.ROLES.items()]

    @api.get("/api/sys/audit")
    def audit(request: Request):
        with factory() as db:
            protect(db, request, role="sys_admin")
            # Sys audit only: do not disclose target URLs, domains or link identifiers to Sys admins.
            events = (
                "login_failed",
                "password_verified",
                "password_changed",
                "mfa_failed",
                "mfa_enrolled",
                "login_success",
                "logout",
                "user_created",
                "user_access_changed",
                "organization_updated",
                "logo_changed",
                "logo_reset",
                "bootstrap_admin",
                "ldap_config_updated",
                "ldap_test_failed",
                "ldap_test_success",
                "ldap_unavailable",
                "ad_user_created",
                "ad_user_imported",
                "ad_user_converted",
                "ad_session_revoked",
                "ad_session_unverified",
                "windows_config_updated",
                "windows_login_success",
                "windows_login_failed",
                "windows_session_revoked",
                "ldap_login_success",
                "ldap_login_failed",
                "local_login_success",
                "local_login_failed",
            )
            rows = db.scalars(select(Audit).where(Audit.event.in_(events)).order_by(Audit.id.desc()).limit(200))
            result = [
                {
                    "id": r.id,
                    "event": r.event,
                    "subject": r.subject,
                    "actor": r.actor,
                    "created_at": sessions.aware(r.created_at).isoformat(),
                }
                for r in rows
            ]
            db.commit()
            return result

    @api.get("/api/info")
    def info(request: Request):
        with factory() as db:
            protect(db, request)
            db.commit()
            return {
                "name": "VAMIREO.linkprotect",
                "version": version,
                "status": "Entwicklungsstand – nicht produktionsbereit",
                "license": "GPL-3.0-or-later",
            }

    @api.get("/api/work/links")
    def links(request: Request):
        with factory() as db:
            protect(db, request, role="reviewer")
            rows = db.scalars(select(Link).where(Link.expires_at > now()).order_by(Link.created_at.desc()).limit(200))
            result = [
                {
                    "id": link.id,
                    "domain": link.host.replace(".", "[.]"),
                    "status": service.status(db, link),
                    "created_at": sessions.aware(link.created_at).isoformat(),
                    "expires_at": sessions.aware(link.expires_at).isoformat(),
                }
                for link in rows
            ]
            db.commit()
            return result

    @api.post("/api/work/links/{link_id}/inspect")
    def inspect_link(link_id: str, request: Request):
        with factory() as db:
            _, user, _ = protect(db, request, role="reviewer", mutation=True)
            link = db.get(Link, link_id)
            if not link or sessions.aware(link.expires_at) <= now():
                raise HTTPException(404, "Link nicht verfügbar.")
            value = Fernet(settings.encryption_key).decrypt(link.ciphertext).decode()
            value = value.replace("https://", "hxxps://").replace("http://", "hxxp://").replace(".", "[.]")
            accounts.audit(db, "link_inspected", link.id, user.id)
            db.commit()
            return {"defanged_url": value}

    @api.post("/api/work/links/{link_id}/decision")
    def decision(link_id: str, body: LinkDecision, request: Request):
        with factory() as db:
            _, user, _ = protect(db, request, role="reviewer", mutation=True)
            link = db.get(Link, link_id, with_for_update=True)
            if not link or sessions.aware(link.expires_at) <= now():
                raise HTTPException(404, "Link nicht verfügbar.")
            if body.decision == "approve" and link.scheme != "https":
                raise HTTPException(400, "Nur HTTPS-Links sind freigabefähig.")
            link.state = "approved" if body.decision == "approve" else "denied"
            accounts.audit(db, "link_" + body.decision, link.id, user.id)
            db.commit()
            return {"status": service.status(db, link)}

    return api
