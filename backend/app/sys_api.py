"""Sign-in, sessions and the Sys pages for organization, accounts and directory."""

import base64
import hashlib
import secrets

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import Response as BinaryResponse
from pydantic import BaseModel, Field
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app import authz, settings_store
from app.authn import accounts, kerberos, ldap_accounts, ldap_config, mfa, sessions, throttle
from app.authn.directory import AuthRejected
from app.authn.ldap_config import LdapForm
from app.authn.passwords import hash_password, policy_violations, verify_password
from app.branding import MAX_LOGO, MalwareFound, ScanUnavailable, clean_image, scan
from app.deps import SIGNED_IN, Ctx, Deps, body_reader
from app.mail import release_notes
from app.models import KerberosConfig, Organization, Role, User, UserSession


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
    email: str = Field(default="", max_length=254)


class ChangeUser(BaseModel):
    role: str = Field(min_length=1, max_length=48)
    active: bool
    # Only for local accounts; directory accounts take both from the AD.
    display_name: str | None = Field(default=None, min_length=1, max_length=128)
    email: str | None = Field(default=None, max_length=254)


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


def checked_image(data: bytes, what: str) -> bytes:
    """Virus scan first, then re-encoding. Nothing is stored unless both succeed."""
    try:
        scan(data)
        return clean_image(data)
    except MalwareFound:
        raise HTTPException(400, "Datei wurde als schädlich erkannt.") from None
    except ScanUnavailable:
        raise HTTPException(503, f"Virenprüfung nicht verfügbar. {what} wurde nicht geändert.") from None
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from None


STAGES = ("password_change", "mfa_setup", "mfa_verify", "active")


def router(deps: Deps) -> APIRouter:
    api = APIRouter()
    settings, factory = deps.settings, deps.factory
    key = settings.signing_key
    origin, rate, guard = deps.origin, deps.rate, deps.guard

    def state(db, token, user, sess):
        role = db.get(Role, user.role)
        return {
            "stage": sess.stage,
            "user": accounts.public(user),
            "csrf": sessions.csrf(key, token),
            "auth_method": "kerberos"
            if sess.kerberos_revision is not None
            else "ldap"
            if user.source == "ad"
            else "local",
            "role_name": role.name if role else "",
            "permissions": sorted(authz.permissions(db, user)) if sess.stage == "active" else [],
        }

    def protect(db, request, mutation=False, stages=("active",), lock=False, touch=True):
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
        return token, user, sess

    def rotate(db, response, user, sess, stage):
        db.delete(sess)
        token, new = sessions.create(db, user, stage)
        db.flush()
        sessions.set_cookie(response, token)
        return state(db, token, user, new)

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
                if not cfg.enabled or (user and (not user.active or authz.is_sys(db, user) or user.source != "ad")):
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
            return state(db, token, user, sess)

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
                deps.client(request),
                # A terminal server signs in many people from one address; the account limit still applies.
                600,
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
            if existing and (existing.source != "ad" or not existing.active or authz.is_sys(db, existing)):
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
            return state(db, token, user, sess)

    @api.get("/api/auth/session")
    def get_session(request: Request, check: bool = False):
        with factory() as db:
            token, user, sess = protect(db, request, stages=STAGES, touch=not check)
            db.commit()
            return state(db, token, user, sess)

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
            o = db.get(Organization, 1)
            names = (o.name, o.short_name, o.website) if o else ()
            violations = policy_violations(body.password, user.username, (*names, settings.public_url))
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
            return state(db, token, user, new)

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
    def read_org(ctx: Ctx = Depends(guard("sys.organization.read"))):
        o = org(ctx.db)
        result = {k: getattr(o, k) for k in OrgForm.model_fields} | {"has_logo": bool(o.logo)}
        ctx.db.commit()
        return result

    @api.put("/api/sys/organization")
    def write_org(body: OrgForm, ctx: Ctx = Depends(guard("sys.organization.write"))):
        o = org(ctx.db, True)
        after = {k: v.strip() for k, v in body.model_dump().items()}
        if after["website"] and not after["website"].startswith("https://"):
            raise HTTPException(400, "Website muss mit https:// beginnen.")
        before = {k: getattr(o, k) for k in after}
        for k, v in after.items():
            setattr(o, k, v)
        accounts.audit(ctx.db, "organization_updated", "organization", ctx.user.id, accounts.changes(before, after))
        ctx.db.commit()
        return {"ok": True}

    @api.put("/api/sys/organization/logo")
    def upload_logo(
        ctx: Ctx = Depends(guard("sys.organization.write")),
        data: bytes = Depends(body_reader(MAX_LOGO, "Das Logo darf höchstens 1 MB groß sein.")),
    ):
        org(ctx.db, True).logo = checked_image(data, "Logo")
        accounts.audit(ctx.db, "logo_changed", "organization", ctx.user.id)
        ctx.db.commit()
        return {"ok": True}

    @api.delete("/api/sys/organization/logo")
    def delete_logo(ctx: Ctx = Depends(guard("sys.organization.write"))):
        org(ctx.db, True).logo = None
        accounts.audit(ctx.db, "logo_reset", "organization", ctx.user.id)
        ctx.db.commit()
        return {"ok": True}

    @api.get("/api/sys/users")
    def users(ctx: Ctx = Depends(guard("sys.users.read"))):
        names = {r.id: r.name for r in ctx.db.scalars(select(Role))}
        rows = ctx.db.scalars(select(User).order_by(User.username).limit(2000))
        return [accounts.public(u) | {"role_name": names.get(u.role, "")} for u in rows]

    @api.post("/api/sys/users", status_code=201)
    def create_user(body: CreateUser, ctx: Ctx = Depends(guard("sys.users.write"))):
        try:
            if body.email.strip() and not accounts.clean_email(body.email):
                raise ValueError("Ungültige E-Mail-Adresse.")
            user = accounts.new_user(body.username, body.display_name, body.password, email=body.email)
            ctx.db.add(user)
            accounts.audit(ctx.db, "user_created", user.id, ctx.user.id, {"benutzername": user.username})
            ctx.db.commit()
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from None
        except IntegrityError:
            raise HTTPException(409, "Benutzername bereits vergeben.") from None
        return accounts.public(user)

    def other_user(ctx: Ctx, user_id: str) -> User:
        """Locks an account the actor may change: never the own one, never one with more Sys rights."""
        if user_id == ctx.user.id:
            raise HTTPException(403, "Das eigene Konto kann hier nicht geändert werden.")
        user = ctx.db.get(User, user_id, with_for_update=True)
        if not user:
            raise HTTPException(404, "Benutzer nicht vorhanden.")
        if not authz.covers(ctx.permissions, ctx.db.get(Role, user.role)):
            raise HTTPException(403, "Dieses Konto hat Sys-Rechte, die Ihnen fehlen.")
        return user

    @api.put("/api/sys/users/{user_id}")
    def change_user(user_id: str, body: ChangeUser, ctx: Ctx = Depends(guard("sys.users.write"))):
        db = ctx.db
        user = other_user(ctx, user_id)
        role = db.get(Role, body.role)
        if not role:
            raise HTTPException(400, "Rolle nicht vorhanden.")
        if role.area == authz.SYS and user.source != "local":
            raise HTTPException(400, "Sys-Rechte nur für lokale Konten.")
        if not authz.covers(ctx.permissions, role):
            raise HTTPException(403, "Sie können keine Sys-Rechte vergeben, die Ihnen selbst fehlen.")
        after: dict = {"role": body.role, "active": body.active}
        if user.source == "local":
            if body.display_name is not None and body.display_name.strip():
                after["display_name"] = body.display_name.strip()
            if body.email is not None:
                if body.email.strip() and not accounts.clean_email(body.email):
                    raise HTTPException(400, "Ungültige E-Mail-Adresse.")
                after["email"] = body.email.strip()
        before = {k: getattr(user, k) for k in after}
        for k, v in after.items():
            setattr(user, k, v)
        if before["role"] != user.role or before["active"] != user.active:
            sessions.revoke_all(db, user.id)
        details = accounts.changes(before, after, hidden=("display_name", "email"))
        accounts.audit(db, "user_access_changed", user.id, ctx.user.id, details)
        db.commit()
        return accounts.public(user)

    @api.post("/api/sys/users/{user_id}/reset-password")
    def reset_password(user_id: str, ctx: Ctx = Depends(guard("sys.users.write"))):
        user = other_user(ctx, user_id)
        if user.source != "local":
            raise HTTPException(400, "AD-Passwörter werden ausschließlich im AD verwaltet.")
        password = secrets.token_urlsafe(18)
        user.password_hash = hash_password(password)
        user.password_change_required = True
        sessions.revoke_all(ctx.db, user.id)
        accounts.audit(ctx.db, "password_reset", user.id, ctx.user.id)
        ctx.db.commit()
        # Shown exactly once to the administrator; the person has to change it at the next sign-in.
        return {"password": password}

    @api.post("/api/sys/users/{user_id}/reset-mfa")
    def reset_mfa(user_id: str, ctx: Ctx = Depends(guard("sys.users.write"))):
        user = other_user(ctx, user_id)
        if user.source != "local":
            raise HTTPException(400, "Nur lokale Konten haben eine Zwei-Faktor-Anmeldung.")
        user.mfa_secret, user.mfa_step, user.recovery_hashes = None, None, []
        sessions.revoke_all(ctx.db, user.id)
        accounts.audit(ctx.db, "mfa_reset", user.id, ctx.user.id)
        ctx.db.commit()
        return accounts.public(user)

    @api.get("/api/sys/ldap")
    def ldap_read(ctx: Ctx = Depends(guard("sys.ldap.read"))):
        return ldap_config.public(ldap_config.get_config(ctx.db))

    @api.put("/api/sys/ldap")
    def ldap_write(body: LdapForm, ctx: Ctx = Depends(guard("sys.ldap.write"))):
        db = ctx.db
        old = ldap_config.get_config(db, True)
        if old.revision != body.revision:
            raise HTTPException(409, "Konfiguration wurde zwischenzeitlich geändert. Bitte neu laden.")
        before = ldap_config.public(old)
        try:
            new = ldap_config.candidate(body, old, settings.encryption_key)
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from None
        new.revision = old.revision + 1
        details = accounts.changes(before, ldap_config.public(new), hidden=("ca_certificates_pem",))
        if body.bind_password is not None:
            details["bind_password"] = "geändert"  # noqa: S105 - marker, not a value
        db.merge(new)
        accounts.audit(db, "ldap_config_updated", "ldap", ctx.user.id, details)
        db.commit()
        return ldap_config.public(new)

    @api.get("/api/sys/kerberos")
    def windows_read(ctx: Ctx = Depends(guard("sys.kerberos.read"))):
        return kerberos.inspect(kerberos.config(ctx.db), settings.public_url, ldap_config.get_config(ctx.db))

    @api.put("/api/sys/kerberos")
    def windows_write(body: kerberos.KerberosForm, ctx: Ctx = Depends(guard("sys.kerberos.write"))):
        db = ctx.db
        old = kerberos.config(db, True)
        if old.revision != body.revision:
            raise HTTPException(409, "Konfiguration wurde zwischenzeitlich geändert. Bitte neu laden.")
        realm = body.realm.strip().upper()
        if realm and not kerberos.fqdn(realm):
            raise HTTPException(400, "Gültigen, vollqualifizierten Kerberos-Realm eingeben.")
        fields = ("enabled", "realm", "auto_login")
        before = {k: getattr(old, k) for k in fields}
        new = KerberosConfig(
            id=1, enabled=body.enabled, realm=realm, auto_login=body.auto_login, revision=old.revision + 1
        )
        info = kerberos.inspect(new, settings.public_url, ldap_config.get_config(db))
        if body.enabled and info["problems"]:
            raise HTTPException(400, " ".join(info["problems"]))
        details = accounts.changes(before, {k: getattr(new, k) for k in fields})
        db.merge(new)
        accounts.audit(db, "windows_config_updated", "kerberos", ctx.user.id, details)
        db.commit()
        return info

    @api.post("/api/sys/ldap/test")
    def ldap_test(body: LdapForm, ctx: Ctx = Depends(guard("sys.ldap.write"))):
        db = ctx.db
        try:
            new = ldap_config.candidate(
                body, ldap_config.get_config(db), settings.encryption_key, require_complete=True
            )
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from None
        try:
            result = ldap_config.directory(new, settings.encryption_key, require_enabled=False).test_connection()
        except Exception as exc:
            accounts.audit(db, "ldap_test_failed", "ldap", ctx.user.id)
            db.commit()
            raise HTTPException(400, ldap_config.error_message(exc)) from None
        accounts.audit(db, "ldap_test_success", "ldap", ctx.user.id)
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
    def import_ad(body: DirectorySelection, ctx: Ctx = Depends(guard("sys.users.write"))):
        db = ctx.db
        directory_user = lookup_ad(db, body.username)
        try:
            user, created = ldap_accounts.get_or_create(db, directory_user)
            if not created:
                raise HTTPException(409, "AD-Konto bereits vorhanden.")
            if body.copy_from:
                template = db.get(User, body.copy_from)
                if not template or authz.is_sys(db, template):
                    raise HTTPException(400, "Nur fachliche Rollen können kopiert werden.")
                user.role = template.role
            accounts.audit(db, "ad_user_imported", user.id, ctx.user.id, {"rolle": user.role})
            db.commit()
        except IntegrityError:
            db.rollback()
            raise HTTPException(409, "Kontoname oder AD-Kennung bereits vergeben.") from None
        return accounts.public(user)

    @api.post("/api/sys/users/{user_id}/convert-ad")
    def convert_ad(user_id: str, body: ConvertAccount, ctx: Ctx = Depends(guard("sys.users.write"))):
        db = ctx.db
        user = db.get(User, user_id, with_for_update=True)
        if not user:
            raise HTTPException(404, "Benutzer nicht vorhanden.")
        if user.id == ctx.user.id or user.source != "local" or authz.is_sys(db, user):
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
        user.email = accounts.clean_email(directory_user.email)
        user.password_hash = ""
        user.password_change_required = False
        user.mfa_secret, user.mfa_step, user.recovery_hashes = None, None, []
        user.role = "none"
        sessions.revoke_all(db, user.id)
        accounts.audit(db, "ad_user_converted", user.id, ctx.user.id)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            raise HTTPException(409, "AD-Kennung bereits vergeben.") from None
        return accounts.public(user)

    @api.get("/api/info")
    def info(ctx: Ctx = Depends(guard(SIGNED_IN))):
        try:
            schema = ctx.db.scalar(text("SELECT version_num FROM alembic_version"))
        except SQLAlchemyError:
            ctx.db.rollback()
            schema = None
        return {
            "name": "VAMIREO.linkprotect",
            "version": deps.version,
            "released": release_notes.release_date(deps.version),
            "status": "Entwicklungsstand – nicht produktionsbereit",
            "license": "GPL-3.0-or-later",
            "schema": schema,
            "helpdesk": settings_store.load(ctx.db).helpdesk,
        }

    return api
