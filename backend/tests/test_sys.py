import os
import io
import time
from datetime import timedelta
import pytest
import pyotp
from PIL import Image
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from app.config import Settings
from app.models import Base, User, UserSession, Organization, Link, now
from app.main import create_app
from app.authn.accounts import new_user
from app.authn.mfa import encrypt
from app.branding import clean_image, MalwareFound, ScanUnavailable
import app.sys_api

ORIGIN="https://portal.example.org"
START="Example-only-temp!64"
NEW="Test-only-Changed!64"
MFA=pyotp.random_base32()

@pytest.fixture()
def env(tmp_path):
    url=os.getenv("TEST_DATABASE_URL",f"sqlite:///{tmp_path/'sys.sqlite'}")
    settings=Settings(url,ORIGIN,"c"*64,b"s"*32,Fernet.generate_key())
    engine=create_engine(url,hide_parameters=True)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        admin=new_user("admin.test","Testverwaltung",START,"sys_admin")
        reviewer=new_user("review.test","Prüfer",START,"reviewer")
        reviewer.password_change_required=False
        reviewer.mfa_secret=encrypt(MFA,settings.encryption_key)
        empty=new_user("empty.test","Testkonto",START)
        db.add_all([admin,reviewer,empty,Organization(id=1,name="",short_name="",address="",phone="",email="",website="")])
        db.commit()
        ids={"admin":admin.id,"reviewer":reviewer.id,"empty":empty.id}
    with TestClient(create_app(settings),base_url=ORIGIN) as c:
        yield c,engine,settings,ids
    Base.metadata.drop_all(engine)
    engine.dispose()

def headers(state=None):
    return {"Origin":ORIGIN,"X-VAMIREO-Login":"1",**({"X-CSRF-Token":state["csrf"]} if state else {})}

def login(c, user, password=START):
    res=c.post("/api/auth/login",json={"username":user,"password":password},headers=headers())
    assert res.status_code==200, res.text
    return res.json()

def admin_login(c):
    state=login(c,"admin.test")
    assert state["stage"]=="password_change" and state["permissions"]==[]
    assert c.get("/api/sys/users").status_code==403
    state=c.post("/api/auth/password",json={"current":START,"password":NEW},headers=headers(state)).json()
    assert state["stage"]=="mfa_setup"
    assert c.get("/api/sys/users").status_code==403
    secret=c.post("/api/auth/mfa/setup",headers=headers(state)).json()["manual_key"]
    assert c.get("/api/auth/mfa/qr").headers["content-type"]=="image/png"
    code=pyotp.TOTP(secret).now()
    active=c.post("/api/auth/mfa/confirm",json={"code":code},headers=headers(state)).json()
    assert active["stage"]=="active"
    assert len(active["recovery_codes"])==10
    return active,secret,code

def test_forced_change_totp_and_separation(env):
    c,engine,settings,ids=env
    assert c.get("/api/sys/users").status_code==401
    res=c.post("/api/auth/login",json={"username":"admin.test","password":START},headers={"Origin":"https://other.example.org","X-VAMIREO-Login":"1"})
    assert res.status_code==403
    active,secret,code=admin_login(c)
    assert c.get("/api/sys/users").status_code==200
    assert c.get("/api/work/links").status_code==403
    assert c.get("/api/auth/session").json().get("recovery_codes") is None
    with Session(engine) as db:
        u=db.get(User,ids["admin"])
        assert secret.encode() not in u.mfa_secret
        assert active["recovery_codes"][0] not in u.recovery_hashes
        assert u.password_hash.startswith("$argon2id$")
        assert db.scalars(select(UserSession)).all()
    # CSRF and self-role protection
    assert c.put("/api/sys/users/"+ids["empty"],json={"role":"reviewer","active":True},headers={"Origin":ORIGIN}).status_code==403
    assert c.put("/api/sys/users/"+ids["admin"],json={"role":"reviewer","active":True},headers=headers(active)).status_code==403
    assert c.put("/api/sys/users/"+ids["empty"],json={"role":"reviewer","active":True},headers=headers(active)).status_code==200
    assert c.post("/api/auth/logout",headers=headers(active)).status_code==200
    state=login(c,"admin.test",NEW)
    assert state["stage"]=="mfa_verify"
    assert c.post("/api/auth/mfa/verify",json={"code":code},headers=headers(state)).status_code==401
    recovered=c.post("/api/auth/mfa/verify",json={"code":active["recovery_codes"][0]},headers=headers(state)).json()
    assert recovered["stage"]=="active"
    c.post("/api/auth/logout",headers=headers(recovered))
    state=login(c,"admin.test",NEW)
    assert c.post("/api/auth/mfa/verify",json={"code":active["recovery_codes"][0]},headers=headers(state)).status_code==401

def test_reviewer_and_new_user(env):
    c,engine,settings,ids=env
    state=login(c,"review.test")
    state=c.post("/api/auth/mfa/verify",json={"code":pyotp.TOTP(MFA).now()},headers=headers(state)).json()
    assert state["stage"]=="active"
    assert c.get("/api/sys/users").status_code==403
    reg=c.post("/api/gateway/register",json={"url":"https://example.org/login?secret=fake"},headers={"Authorization":"Bearer "+"c"*64})
    assert reg.status_code==201
    links=c.get("/api/work/links").json()
    assert len(links)==1
    assert "secret" not in str(links)
    lid=links[0]["id"]
    inspected=c.post("/api/work/links/"+lid+"/inspect",headers=headers(state)).json()
    assert inspected["defanged_url"].startswith("hxxps://example[.]org")
    assert c.post("/api/work/links/"+lid+"/decision",json={"decision":"approve"},headers=headers(state)).json()["status"]=="approved"
    assert c.post("/api/auth/logout",headers=headers(state)).status_code==200
    active,_,_=admin_login(c)
    created=c.post("/api/sys/users",json={"username":"new.test","display_name":"Neuer Test","password":"Dummy-changed-Only!5"},headers=headers(active))
    assert created.status_code==201
    assert created.json()["role"]=="none"

def test_logo_validation_fail_closed(env,monkeypatch):
    c,_,_,_=env
    active,_,_=admin_login(c)
    image=io.BytesIO()
    Image.new("RGB",(40,20),"red").save(image,format="PNG")
    data=image.getvalue()
    def unavailable(data):raise ScanUnavailable()
    monkeypatch.setattr(app.sys_api,"scan",unavailable)
    r=c.put("/api/sys/organization/logo",content=data,headers=headers(active))
    assert r.status_code==503 and c.get("/api/branding/logo").status_code==404
    def malicious(data):raise MalwareFound()
    monkeypatch.setattr(app.sys_api,"scan",malicious)
    assert c.put("/api/sys/organization/logo",content=data,headers=headers(active)).status_code==400
    monkeypatch.setattr(app.sys_api,"scan",lambda data:None)
    assert c.put("/api/sys/organization/logo",content=b"<svg/>",headers=headers(active)).status_code==400
    assert c.put("/api/sys/organization/logo",content=data,headers=headers(active)).status_code==200
    assert c.get("/api/branding/logo").headers["content-type"]=="image/png"
    assert c.delete("/api/sys/organization/logo",headers=headers(active)).status_code==200
    assert c.get("/api/branding/logo").status_code==404
    assert c.put("/api/sys/organization/logo",content=b"x"*(1024*1024+1),headers=headers(active)).status_code==413

def test_session_expiry_and_throttle(env):
    c,engine,_,ids=env
    state=login(c,"review.test")
    with Session(engine) as db:
        sess=db.scalar(select(UserSession).where(UserSession.user_id==ids["reviewer"]))
        sess.idle_until=now()-timedelta(seconds=1)
        db.commit()
    assert c.get("/api/auth/session").status_code==401
    for _ in range(8):
        assert c.post("/api/auth/login",json={"username":"absent.test","password":"bogus"},headers=headers()).status_code==401
    assert c.post("/api/auth/login",json={"username":"absent.test","password":"bogus"},headers=headers()).status_code==429
