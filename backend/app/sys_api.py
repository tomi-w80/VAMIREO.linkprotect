"""Authenticated administration and separate reviewer endpoints."""
from typing import Literal
import hashlib
from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import Response as BinaryResponse
from pydantic import BaseModel,Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from starlette.concurrency import run_in_threadpool
from cryptography.fernet import Fernet
from app.models import User, UserSession, Organization, Audit, Link, now
from app.authn import accounts, sessions, mfa, throttle
from app.authn.passwords import verify_password, hash_password, policy_violations
from app.branding import scan, clean_image, MalwareFound, ScanUnavailable, MAX_LOGO
from app import service

class Login(BaseModel):
    username:str=Field(min_length=1,max_length=64)
    password:str=Field(min_length=1,max_length=256)

class PasswordChange(BaseModel):
    current:str=Field(min_length=1,max_length=256)
    password:str=Field(min_length=12,max_length=256)

class Code(BaseModel):
    code:str=Field(min_length=1,max_length=64)

class CreateUser(BaseModel):
    username:str=Field(min_length=3,max_length=64)
    display_name:str=Field(min_length=1,max_length=128)
    password:str=Field(min_length=12,max_length=256)

class ChangeUser(BaseModel):
    role:Literal["none","sys_admin","reviewer"]
    active:bool

class OrgForm(BaseModel):
    name:str=Field(max_length=200)
    short_name:str=Field(max_length=80)
    address:str=Field(max_length=300)
    phone:str=Field(max_length=64)
    email:str=Field(max_length=200)
    website:str=Field(max_length=300)

class LinkDecision(BaseModel):
    decision:Literal["approve","deny"]

STAGES=("password_change","mfa_setup","mfa_verify","active")

def router(settings, factory, version):
    api=APIRouter()
    key=settings.signing_key

    def origin(request):
        if request.headers.get("Origin") != settings.public_url:
            raise HTTPException(403,"Ungültige Herkunft der Anfrage.")

    def rate(db, request, username, scope):
        # Behind nginx all connections currently share proxy IP. Per-account bucket is independent.
        throttle.attempt(db,key,scope+"-source",request.client.host if request.client else "unknown",60)
        throttle.attempt(db,key,scope+"-account",username.lower(),8)

    def state(token,user,sess):
        return {"stage":sess.stage,"user":accounts.public(user),"csrf":sessions.csrf(key,token),
                "permissions":accounts.ROLES.get(user.role,accounts.ROLES["none"])["permissions"] if sess.stage=="active" else []}

    def protect(db, request, role=None, mutation=False, stages=("active",), lock=False):
        if mutation: origin(request)
        token,user,sess=sessions.load(db,request,key,stages=stages,mutation=mutation,lock=lock or mutation)
        if role: sessions.require(user,role)
        return token,user,sess

    def rotate(db,response,user,sess,stage):
        db.delete(sess)
        token,new=sessions.create(db,user,stage)
        db.flush()
        sessions.set_cookie(response,token)
        return state(token,user,new)

    @api.post("/api/auth/login")
    def login(body:Login, request:Request,response:Response):
        origin(request)
        if request.headers.get("X-VAMIREO-Login")!="1":
            raise HTTPException(403,"Ungültige Anmeldung.")
        username=body.username.strip().lower()
        with factory() as db:
            rate(db,request,username,"login")
            user=db.scalar(select(User).where(User.username==username).with_for_update())
            valid=verify_password(user.password_hash if user else None,body.password)
            if not valid or not user or not user.active or user.source!="local":
                accounts.audit(db,"login_failed", user.id if user else "unknown")
                db.commit()
                raise HTTPException(401,"Anmeldung fehlgeschlagen.")
            stage="password_change" if user.password_change_required else "mfa_verify" if user.mfa_secret else "mfa_setup"
            # Drop prior partial sessions; active sessions unaffected.
            old=db.get(UserSession,sessions.digest(request.cookies.get(sessions.COOKIE,"")))
            if old:
                db.delete(old)
            token,sess=sessions.create(db,user,stage)
            accounts.audit(db,"password_verified",user.id,user.id)
            db.commit()
            sessions.set_cookie(response,token)
            return state(token,user,sess)

    @api.get("/api/auth/session")
    def get_session(request:Request):
        with factory() as db:
            token,user,sess=protect(db,request,stages=STAGES)
            db.commit()
            return state(token,user,sess)

    @api.post("/api/auth/password")
    def change_password(body:PasswordChange,request:Request,response:Response):
        origin(request)
        with factory() as db:
            _,user,_=protect(db,request,stages=("password_change","active"))
            ident=user.id
        with factory() as db:
            rate(db,request,ident,"password_change")
        with factory() as db:
            token,user,sess=protect(db,request,mutation=True,stages=("password_change","active"))
            if not verify_password(user.password_hash,body.current):
                raise HTTPException(400,"Aktuelles Passwort ist falsch.")
            violations=policy_violations(body.password,user.username)
            if violations or body.current==body.password:
                raise HTTPException(400," ".join(violations) or "Neues Passwort muss sich unterscheiden.")
            user.password_hash=hash_password(body.password)
            user.password_change_required=False
            # Revoke every session, including this one, then issue a new preauth.
            sessions.revoke_all(db,user.id)
            token,new=sessions.create(db,user,"mfa_verify" if user.mfa_secret else "mfa_setup")
            accounts.audit(db,"password_changed",user.id,user.id)
            db.commit()
            sessions.set_cookie(response,token)
            return state(token,user,new)

    @api.post("/api/auth/mfa/setup")
    def setup_mfa(request:Request):
        with factory() as db:
            token,user,sess=protect(db,request,mutation=True,stages=("mfa_setup",))
            if user.mfa_secret:
                raise HTTPException(409,"Zwei-Faktor ist bereits eingerichtet.")
            if not sess.pending_mfa:
                sess.pending_mfa=mfa.encrypt(mfa.make_secret(),settings.encryption_key)
            secret=mfa.decrypt(sess.pending_mfa,settings.encryption_key)
            db.commit()
            # Provisioning secret is intentionally shown only in this short-lived setup flow.
            return {"manual_key":secret}

    @api.get("/api/auth/mfa/qr")
    def qr(request:Request):
        with factory() as db:
            _,user,sess=protect(db,request,stages=("mfa_setup",))
            if not sess.pending_mfa:
                raise HTTPException(404,"Einrichtung nicht gestartet.")
            return BinaryResponse(mfa.provisioning_png(user.username,mfa.decrypt(sess.pending_mfa,settings.encryption_key)),media_type="image/png")

    def verify_step(body,request,response,setup:bool):
        origin(request)
        stage="mfa_setup" if setup else "mfa_verify"
        # Counters are committed separately before locking the actual account/session.
        with factory() as db:
            _,user,_=protect(db,request,stages=(stage,))
            ident=user.id
        with factory() as db:
            rate(db,request,ident,"mfa")
        with factory() as db:
            token,user,sess=protect(db,request,mutation=True,stages=(stage,))
            blob=sess.pending_mfa if setup else user.mfa_secret
            if not blob or (setup and user.mfa_secret):
                raise HTTPException(409,"Zwei-Faktor-Einrichtung nicht verfügbar.")
            secret=mfa.decrypt(blob,settings.encryption_key)
            if not mfa.verify_code(secret,body.code,user):
                if setup or not mfa.consume_recovery(user,key,body.code):
                    accounts.audit(db,"mfa_failed",user.id,user.id)
                    db.commit()
                    raise HTTPException(401,"Code ungültig oder bereits verwendet.")
            codes=[]
            if setup:
                user.mfa_secret=blob
                codes,user.recovery_hashes=mfa.recovery_codes(key)
            result=rotate(db,response,user,sess,"active")
            accounts.audit(db,"mfa_enrolled" if setup else "login_success",user.id,user.id)
            db.commit()
            if setup: result["recovery_codes"]=codes
            return result

    @api.post("/api/auth/mfa/confirm")
    def confirm(body:Code,request:Request,response:Response):
        return verify_step(body,request,response,True)

    @api.post("/api/auth/mfa/verify")
    def verify(body:Code,request:Request,response:Response):
        return verify_step(body,request,response,False)

    @api.post("/api/auth/logout")
    def logout(request:Request,response:Response):
        with factory() as db:
            _,user,sess=protect(db,request,mutation=True,stages=STAGES)
            db.delete(sess)
            accounts.audit(db,"logout",user.id,user.id)
            db.commit()
            sessions.clear_cookie(response)
            return {"ok":True}

    def org(db, lock=False):
        o=db.get(Organization,1,with_for_update=lock)
        if not o:
            o=Organization(id=1,name="",short_name="",address="",phone="",email="",website="")
            db.add(o)
            db.flush()
        return o

    @api.get("/api/branding")
    def get_branding():
        with factory() as db:
            o=db.get(Organization,1)
            return {"name":o.name if o else "","short_name":o.short_name if o else "","has_logo":bool(o and o.logo),"logo_version":hashlib.sha256(o.logo).hexdigest()[:16] if o and o.logo else ""}

    @api.get("/api/branding/logo")
    def get_logo():
        with factory() as db:
            o=db.get(Organization,1)
            if not o or not o.logo:
                raise HTTPException(404,"Kein eigenes Logo.")
            return BinaryResponse(o.logo,media_type="image/png")

    @api.get("/api/sys/organization")
    def read_org(request:Request):
        with factory() as db:
            protect(db,request,role="sys_admin")
            o=org(db)
            result={k:getattr(o,k) for k in OrgForm.model_fields}
            db.commit()
            return {**result,"has_logo":bool(o.logo)}

    @api.put("/api/sys/organization")
    def write_org(body:OrgForm,request:Request):
        with factory() as db:
            _,user,_=protect(db,request,role="sys_admin",mutation=True)
            o=org(db,True)
            if body.website and not body.website.startswith("https://"):
                raise HTTPException(400,"Website muss mit https:// beginnen.")
            for k,v in body.model_dump().items(): setattr(o,k,v.strip())
            accounts.audit(db,"organization_updated","organization",user.id)
            db.commit()
            return {"ok":True}

    @api.put("/api/sys/organization/logo")
    async def upload_logo(request:Request):
        with factory() as db: protect(db,request,role="sys_admin",mutation=True)
        data=bytearray()
        async for part in request.stream():
            if len(data)+len(part)>MAX_LOGO: raise HTTPException(413,"Das Logo darf höchstens 1 MB groß sein.")
            data.extend(part)
        try:
            await run_in_threadpool(scan,bytes(data))
            logo=await run_in_threadpool(clean_image,bytes(data))
        except MalwareFound: raise HTTPException(400,"Datei wurde als schädlich erkannt.")
        except ScanUnavailable: raise HTTPException(503,"Virenprüfung nicht verfügbar. Logo wurde nicht geändert.")
        except ValueError as exc: raise HTTPException(400,str(exc))
        with factory() as db:
            _,user,_=protect(db,request,role="sys_admin",mutation=True)
            o=org(db,True);o.logo=logo
            accounts.audit(db,"logo_changed","organization",user.id)
            db.commit()
        return {"ok":True}

    @api.delete("/api/sys/organization/logo")
    def delete_logo(request:Request):
        with factory() as db:
            _,user,_=protect(db,request,role="sys_admin",mutation=True)
            org(db,True).logo=None
            accounts.audit(db,"logo_reset","organization",user.id)
            db.commit()
        return {"ok":True}

    @api.get("/api/sys/users")
    def users(request:Request):
        with factory() as db:
            protect(db,request,role="sys_admin")
            result=[accounts.public(u) for u in db.scalars(select(User).order_by(User.username).limit(500))]
            db.commit()
            return result

    @api.post("/api/sys/users",status_code=201)
    def create_user(body:CreateUser,request:Request):
        with factory() as db:
            _,actor,_=protect(db,request,role="sys_admin",mutation=True)
            try:
                user=accounts.new_user(body.username,body.display_name,body.password)
                db.add(user)
                accounts.audit(db,"user_created",user.id,actor.id)
                db.commit()
            except ValueError as exc: raise HTTPException(400,str(exc))
            except IntegrityError: raise HTTPException(409,"Benutzername bereits vergeben.")
            return accounts.public(user)

    @api.put("/api/sys/users/{user_id}")
    def change_user(user_id:str, body:ChangeUser,request:Request):
        with factory() as db:
            _,actor,_=protect(db,request,role="sys_admin",mutation=True)
            if user_id==actor.id:
                raise HTTPException(403,"Eigene Rechte und Sperrstatus können nicht geändert werden.")
            user=db.get(User,user_id,with_for_update=True)
            if not user: raise HTTPException(404,"Benutzer nicht vorhanden.")
            if user.source!="local" and body.role=="sys_admin": raise HTTPException(400,"Sys-Rechte nur für lokale Konten.")
            user.role=body.role
            user.active=body.active
            sessions.revoke_all(db,user.id)
            accounts.audit(db,"user_access_changed",user.id,actor.id)
            db.commit()
            return accounts.public(user)

    @api.get("/api/sys/roles")
    def roles(request:Request):
        with factory() as db:
            protect(db,request,role="sys_admin")
            db.commit()
            return [{"id":k,**v} for k,v in accounts.ROLES.items()]

    @api.get("/api/sys/audit")
    def audit(request:Request):
        with factory() as db:
            protect(db,request,role="sys_admin")
            # Sys audit only: do not disclose target URLs, domains or link identifiers to Sys admins.
            events=("login_failed","password_verified","password_changed","mfa_failed","mfa_enrolled","login_success","logout","user_created","user_access_changed","organization_updated","logo_changed","logo_reset","bootstrap_admin")
            rows=db.scalars(select(Audit).where(Audit.event.in_(events)).order_by(Audit.id.desc()).limit(200))
            result=[{"id":r.id,"event":r.event,"subject":r.subject,"actor":r.actor,"created_at":sessions.aware(r.created_at).isoformat()} for r in rows]
            db.commit()
            return result

    @api.get("/api/info")
    def info(request:Request):
        with factory() as db:
            protect(db,request)
            db.commit()
            return {"name":"VAMIREO.linkprotect","version":version,"status":"Entwicklungsstand – nicht produktionsbereit","license":"GPL-3.0-or-later"}

    @api.get("/api/work/links")
    def links(request:Request):
        with factory() as db:
            protect(db,request,role="reviewer")
            rows=db.scalars(select(Link).where(Link.expires_at>now()).order_by(Link.created_at.desc()).limit(200))
            result=[{"id":l.id,"domain":l.host.replace(".","[.]"),"status":service.status(db,l),"created_at":sessions.aware(l.created_at).isoformat(),"expires_at":sessions.aware(l.expires_at).isoformat()} for l in rows]
            db.commit()
            return result

    @api.post("/api/work/links/{link_id}/inspect")
    def inspect_link(link_id:str,request:Request):
        with factory() as db:
            _,user,_=protect(db,request,role="reviewer",mutation=True)
            link=db.get(Link,link_id)
            if not link or sessions.aware(link.expires_at)<=now():raise HTTPException(404,"Link nicht verfügbar.")
            value=Fernet(settings.encryption_key).decrypt(link.ciphertext).decode()
            value=value.replace("https://","hxxps://").replace("http://","hxxp://").replace(".","[.]")
            accounts.audit(db,"link_inspected",link.id,user.id)
            db.commit()
            return {"defanged_url":value}

    @api.post("/api/work/links/{link_id}/decision")
    def decision(link_id:str,body:LinkDecision,request:Request):
        with factory() as db:
            _,user,_=protect(db,request,role="reviewer",mutation=True)
            link=db.get(Link,link_id,with_for_update=True)
            if not link or sessions.aware(link.expires_at)<=now():raise HTTPException(404,"Link nicht verfügbar.")
            if body.decision=="approve" and link.scheme!="https":
                raise HTTPException(400,"Nur HTTPS-Links sind freigabefähig.")
            link.state="approved" if body.decision=="approve" else "denied"
            accounts.audit(db,"link_"+body.decision,link.id,user.id)
            db.commit()
            return {"status":service.status(db,link)}
    return api
