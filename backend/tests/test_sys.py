import io
import os
from datetime import timedelta

import pyotp
import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

import app.sys_api
from app.authn.accounts import new_user
from app.authn.mfa import encrypt
from app.branding import MalwareFound, ScanUnavailable
from app.config import Settings
from app.main import create_app
from app.models import Base, Organization, User, UserSession, now

ORIGIN = "https://portal.example.org"
START = "Example-only-temp!64"
NEW = "Test-only-Changed!64"
MFA = pyotp.random_base32()


@pytest.fixture()
def env(tmp_path):
    url = os.getenv("TEST_DATABASE_URL", f"sqlite:///{tmp_path / 'sys.sqlite'}")
    settings = Settings(url, ORIGIN, "c" * 64, b"s" * 32, Fernet.generate_key())
    engine = create_engine(url, hide_parameters=True)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        admin = new_user("admin.test", "Testverwaltung", START, "sys_admin")
        reviewer = new_user("review.test", "Prüfer", START, "reviewer")
        reviewer.password_change_required = False
        reviewer.mfa_secret = encrypt(MFA, settings.encryption_key)
        empty = new_user("empty.test", "Testkonto", START)
        db.add_all(
            [
                admin,
                reviewer,
                empty,
                Organization(id=1, name="", short_name="", address="", phone="", email="", website=""),
            ]
        )
        db.commit()
        ids = {"admin": admin.id, "reviewer": reviewer.id, "empty": empty.id}
    with TestClient(create_app(settings), base_url=ORIGIN) as c:
        yield c, engine, settings, ids
    Base.metadata.drop_all(engine)
    engine.dispose()


def headers(state=None):
    return {"Origin": ORIGIN, "X-VAMIREO-Login": "1", **({"X-CSRF-Token": state["csrf"]} if state else {})}


def login(c, user, password=START):
    res = c.post("/api/auth/login", json={"username": user, "password": password}, headers=headers())
    assert res.status_code == 200, res.text
    return res.json()


def admin_login(c):
    state = login(c, "admin.test")
    assert state["stage"] == "password_change" and state["permissions"] == []
    assert c.get("/api/sys/users").status_code == 403
    state = c.post("/api/auth/password", json={"current": START, "password": NEW}, headers=headers(state)).json()
    assert state["stage"] == "mfa_setup"
    assert c.get("/api/sys/users").status_code == 403
    secret = c.post("/api/auth/mfa/setup", headers=headers(state)).json()["manual_key"]
    assert c.get("/api/auth/mfa/qr").headers["content-type"] == "image/png"
    code = pyotp.TOTP(secret).now()
    active = c.post("/api/auth/mfa/confirm", json={"code": code}, headers=headers(state)).json()
    assert active["stage"] == "active"
    assert len(active["recovery_codes"]) == 10
    return active, secret, code


def test_forced_change_totp_and_separation(env):
    c, engine, settings, ids = env
    assert c.get("/api/sys/users").status_code == 401
    res = c.post(
        "/api/auth/login",
        json={"username": "admin.test", "password": START},
        headers={"Origin": "https://other.example.org", "X-VAMIREO-Login": "1"},
    )
    assert res.status_code == 403
    active, secret, code = admin_login(c)
    assert c.get("/api/sys/users").status_code == 200
    assert c.get("/api/work/links").status_code == 403
    assert c.get("/api/auth/session").json().get("recovery_codes") is None
    with Session(engine) as db:
        u = db.get(User, ids["admin"])
        assert secret.encode() not in u.mfa_secret
        assert active["recovery_codes"][0] not in u.recovery_hashes
        assert u.password_hash.startswith("$argon2id$")
        assert db.scalars(select(UserSession)).all()
    # CSRF and self-role protection
    assert (
        c.put(
            "/api/sys/users/" + ids["empty"], json={"role": "reviewer", "active": True}, headers={"Origin": ORIGIN}
        ).status_code
        == 403
    )
    assert (
        c.put(
            "/api/sys/users/" + ids["admin"], json={"role": "reviewer", "active": True}, headers=headers(active)
        ).status_code
        == 403
    )
    assert (
        c.put(
            "/api/sys/users/" + ids["empty"], json={"role": "reviewer", "active": True}, headers=headers(active)
        ).status_code
        == 200
    )
    assert c.post("/api/auth/logout", headers=headers(active)).status_code == 200
    state = login(c, "admin.test", NEW)
    assert state["stage"] == "mfa_verify"
    assert c.post("/api/auth/mfa/verify", json={"code": code}, headers=headers(state)).status_code == 401
    recovered = c.post(
        "/api/auth/mfa/verify", json={"code": active["recovery_codes"][0]}, headers=headers(state)
    ).json()
    assert recovered["stage"] == "active"
    c.post("/api/auth/logout", headers=headers(recovered))
    state = login(c, "admin.test", NEW)
    assert (
        c.post("/api/auth/mfa/verify", json={"code": active["recovery_codes"][0]}, headers=headers(state)).status_code
        == 401
    )


def test_new_password_must_not_be_the_organisation_name(env):
    c, engine, _, _ = env
    state = login(c, "admin.test")
    with Session(engine) as db:
        organization = db.get(Organization, 1) or Organization(id=1)
        organization.name = "Musterwerk Nord"
        db.add(organization)
        db.commit()
    for weak in ("Musterwerk2026!!", "Linkprotect2026!"):
        refused = c.post("/api/auth/password", json={"current": START, "password": weak}, headers=headers(state))
        assert refused.status_code == 400 and "Namen der Organisation" in refused.json()["detail"]
    accepted = c.post("/api/auth/password", json={"current": START, "password": NEW}, headers=headers(state))
    assert accepted.status_code == 200


def test_reviewer_and_new_user(env):
    c, engine, settings, ids = env
    state = login(c, "review.test")
    state = c.post("/api/auth/mfa/verify", json={"code": pyotp.TOTP(MFA).now()}, headers=headers(state)).json()
    assert state["stage"] == "active"
    assert c.get("/api/sys/users").status_code == 403
    reg = c.post(
        "/api/gateway/links",
        json={"urls": ["https://example.org/login?secret=fake"]},
        headers={"Authorization": "Bearer " + "c" * 64},
    )
    assert reg.status_code == 201
    links = c.get("/api/work/links").json()["items"]
    assert len(links) == 1
    assert "secret" not in str(links)
    lid = links[0]["id"]
    inspected = c.post("/api/work/links/" + lid + "/inspect", headers=headers(state)).json()
    assert inspected["defanged_url"].startswith("hxxps://example[.]org")
    assert (
        c.post("/api/work/links/" + lid + "/decision", json={"decision": "approve"}, headers=headers(state)).json()[
            "status"
        ]
        == "approved"
    )
    assert c.post("/api/auth/logout", headers=headers(state)).status_code == 200
    active, _, _ = admin_login(c)
    created = c.post(
        "/api/sys/users",
        json={"username": "new.test", "display_name": "Neuer Test", "password": "Dummy-changed-Only!5"},
        headers=headers(active),
    )
    assert created.status_code == 201
    assert created.json()["role"] == "none"


def test_logo_validation_fail_closed(env, monkeypatch):
    c, _, _, _ = env
    active, _, _ = admin_login(c)
    image = io.BytesIO()
    Image.new("RGB", (40, 20), "red").save(image, format="PNG")
    data = image.getvalue()

    def unavailable(data):
        raise ScanUnavailable()

    monkeypatch.setattr(app.sys_api, "scan", unavailable)
    r = c.put("/api/sys/organization/logo", content=data, headers=headers(active))
    assert r.status_code == 503 and c.get("/api/branding/logo").status_code == 404

    def malicious(data):
        raise MalwareFound()

    monkeypatch.setattr(app.sys_api, "scan", malicious)
    assert c.put("/api/sys/organization/logo", content=data, headers=headers(active)).status_code == 400
    monkeypatch.setattr(app.sys_api, "scan", lambda data: None)
    assert c.put("/api/sys/organization/logo", content=b"<svg/>", headers=headers(active)).status_code == 400
    assert c.put("/api/sys/organization/logo", content=data, headers=headers(active)).status_code == 200
    assert c.get("/api/branding/logo").headers["content-type"] == "image/png"
    assert c.delete("/api/sys/organization/logo", headers=headers(active)).status_code == 200
    assert c.get("/api/branding/logo").status_code == 404
    assert (
        c.put("/api/sys/organization/logo", content=b"x" * (1024 * 1024 + 1), headers=headers(active)).status_code
        == 413
    )


def test_session_expiry_and_throttle(env):
    c, engine, _, ids = env
    login(c, "review.test")
    with Session(engine) as db:
        sess = db.scalar(select(UserSession).where(UserSession.user_id == ids["reviewer"]))
        sess.idle_until = now() - timedelta(seconds=1)
        db.commit()
    assert c.get("/api/auth/session").status_code == 401
    for _ in range(8):
        assert (
            c.post(
                "/api/auth/login", json={"username": "absent.test", "password": "bogus"}, headers=headers()
            ).status_code
            == 401
        )
    assert (
        c.post("/api/auth/login", json={"username": "absent.test", "password": "bogus"}, headers=headers()).status_code
        == 429
    )


# AD API tests use fake directory responses, never a real employee or server.
from app.authn import ldap_config
from app.authn.directory import AuthRejected, DirectoryUnavailable, DirectoryUser, RevalidationResult
from app.models import LdapConfig

GUID_A = "00000000-0000-4000-8000-000000000001"
GUID_B = "00000000-0000-4000-8000-000000000002"
LDAP_FORM = {
    "enabled": True,
    "host": "dc.example.test",
    "security": "ldaps",
    "base_dn": "DC=example,DC=test",
    "bind_dn": "CN=service,DC=example,DC=test",
    "bind_password": "only-fake-bind-secret",
    "access_group_dn": "CN=Linkprotect,DC=example,DC=test",
    "ca_certificates_pem": "",
    "revision": 1,
}


class FakeDirectory:
    def __init__(self):
        self.member = True
        self.online = True
        self.calls = []
        self.names = {"ad.test": GUID_A, "empty.test": GUID_B}

    def user(self, name):
        return DirectoryUser("CN=" + name + ",DC=example,DC=test", self.names[name], name, "Synthetic", "Account", None)

    def authenticate(self, name, password):
        self.calls.append(name)
        if not self.online:
            raise DirectoryUnavailable("directory_unavailable")
        if name not in self.names or password != "only-fake-directory-password":
            raise AuthRejected("invalid_credentials")
        if not self.member:
            raise AuthRejected("not_in_group")
        return self.user(name)

    def lookup(self, name):
        if not self.online:
            raise DirectoryUnavailable("directory_unavailable")
        if name not in self.names:
            raise AuthRejected("user_not_found")
        return self.user(name), "ok", self.member

    def revalidate(self, guid):
        if not self.online:
            raise DirectoryUnavailable("directory_unavailable")
        name = next((k for k, v in self.names.items() if v == guid), None)
        return RevalidationResult("ok" if self.member and name else "not_in_group", self.user(name) if name else None)

    def test_connection(self):
        if not self.online:
            raise DirectoryUnavailable("group_not_found")
        return {"server": "dc.example.test", "base_dn_found": True, "group_found": True, "tls_version": "TLSv1.3"}


def configure_ad(c, active, engine, settings, monkeypatch):
    fake = FakeDirectory()
    monkeypatch.setattr(ldap_config, "directory", lambda *a, **kw: fake)
    assert c.post("/api/sys/ldap/test", json=LDAP_FORM, headers=headers(active)).json()["group_found"]
    assert c.get("/api/sys/ldap").json()["enabled"] is False
    r = c.put("/api/sys/ldap", json=LDAP_FORM, headers=headers(active))
    assert r.status_code == 200, r.text
    result = r.json()
    assert result["revision"] == 2 and result["has_bind_password"] and "bind_password" not in result
    with Session(engine) as db:
        cfg = db.get(LdapConfig, 1)
        assert LDAP_FORM["bind_password"].encode() not in cfg.bind_password_enc
        assert (
            Fernet(settings.encryption_key).decrypt(cfg.bind_password_enc).endswith(LDAP_FORM["bind_password"].encode())
        )
    return fake, result


def test_ad_config_and_first_login(env, monkeypatch):
    c, engine, settings, ids = env
    assert c.get("/api/sys/ldap").status_code == 401
    admin, _, _ = admin_login(c)
    fake, cfg = configure_ad(c, admin, engine, settings, monkeypatch)
    assert c.put("/api/sys/ldap", json=LDAP_FORM, headers=headers(admin)).status_code == 409
    wrong = {**LDAP_FORM, "revision": 2, "host": "https://dc.example.test"}
    assert c.put("/api/sys/ldap", json=wrong, headers=headers(admin)).status_code == 400
    assert (
        c.put(
            "/api/sys/ldap", json={**LDAP_FORM, "revision": 2, "security": "ldap"}, headers=headers(admin)
        ).status_code
        == 422
    )
    for field, value, message in (
        ("base_dn", "example.test", "Base-DN"),
        ("bind_dn", "service", "Dienstkonto"),
        ("bind_dn", "service@", "Dienstkonto"),
        ("bind_dn", "a@b@example.test", "Dienstkonto"),
        ("access_group_dn", "Linkprotect", "Zugangsgruppe"),
    ):
        refused = c.post("/api/sys/ldap/test", json={**LDAP_FORM, "revision": 2, field: value}, headers=headers(admin))
        assert refused.status_code == 400 and message in refused.json()["detail"], value
    for bind_name in (
        "service@example.test",
        "svc-link.protect@EXAMPLE",
        "EXAMPLE\\service",
        "CN=a,DC=example,DC=test",
    ):
        accepted = {**LDAP_FORM, "revision": 2, "bind_dn": bind_name}
        assert c.post("/api/sys/ldap/test", json=accepted, headers=headers(admin)).status_code == 200, bind_name
    fake.online = False
    test = c.post("/api/sys/ldap/test", json={**LDAP_FORM, "revision": 2}, headers=headers(admin))
    assert test.status_code == 400 and "Zugangsgruppe" in test.json()["detail"]
    assert c.get("/api/sys/users").status_code == 200
    fake.online = True
    with TestClient(create_app(settings), base_url=ORIGIN) as ad:
        # Local account names must never try directory auth, even if an AD name matches.
        r = ad.post(
            "/api/auth/login",
            json={"username": "empty.test", "password": "only-fake-directory-password"},
            headers=headers(),
        )
        assert r.status_code == 401 and not fake.calls
        fake.member = False
        assert (
            ad.post(
                "/api/auth/login",
                json={"username": "ad.test", "password": "only-fake-directory-password"},
                headers=headers(),
            ).status_code
            == 401
        )
        fake.member = True
        state = login(ad, "ad.test", "only-fake-directory-password")
        assert state["stage"] == "active" and state["user"]["source"] == "ad" and state["user"]["role"] == "none"
        uid = state["user"]["id"]
        assert ad.get("/api/sys/ldap").status_code == 403 and ad.get("/api/work/links").status_code == 403
        assert (
            ad.post("/api/auth/password", json={"current": "fake", "password": NEW}, headers=headers(state)).status_code
            == 403
        )
        assert (
            c.put(
                "/api/sys/users/" + uid, json={"role": "sys_admin", "active": True}, headers=headers(admin)
            ).status_code
            == 400
        )
        assert (
            c.put(
                "/api/sys/users/" + uid, json={"role": "reviewer", "active": True}, headers=headers(admin)
            ).status_code
            == 200
        )
        assert ad.get("/api/auth/session").status_code == 401
        state = login(ad, "ad.test", "only-fake-directory-password")
        assert state["user"]["role"] == "reviewer" and ad.get("/api/work/links").status_code == 200
        assert ad.get("/api/sys/users").status_code == 403
        with Session(engine) as db:
            user = db.get(User, uid)
            assert user.directory_id == GUID_A and user.password_hash == "" and user.mfa_secret is None
            sess = db.scalar(select(UserSession).where(UserSession.user_id == uid))
            sess.directory_checked_at = now() - timedelta(minutes=16)
            db.commit()
            sess.idle_until = now() + timedelta(minutes=12)
            db.commit()
            expected_idle = sess.idle_until
        fake.names = {"renamed.test": GUID_A, "empty.test": GUID_B}
        assert ad.get("/api/auth/session?check=true").json()["user"]["username"] == "renamed.test"
        with Session(engine) as db:
            sess = db.scalar(select(UserSession).where(UserSession.user_id == uid))
            assert sess.idle_until == expected_idle

        with Session(engine) as db:
            sess = db.scalar(select(UserSession).where(UserSession.user_id == uid))
            sess.directory_checked_at = now() - timedelta(minutes=16)
            db.commit()
        fake.member = False
        assert ad.get("/api/work/links").status_code == 401
        assert ad.get("/api/auth/session").status_code == 401
    fake.online = False
    assert c.get("/api/sys/users").status_code == 200


def test_ad_import_copy_and_explicit_conversion(env, monkeypatch):
    c, engine, settings, ids = env
    admin, _, _ = admin_login(c)
    fake, cfg = configure_ad(c, admin, engine, settings, monkeypatch)
    imported = c.post(
        "/api/sys/ldap/import", json={"username": "ad.test", "copy_from": ids["reviewer"]}, headers=headers(admin)
    )
    assert imported.status_code == 201 and imported.json()["role"] == "reviewer"
    assert c.post("/api/sys/ldap/import", json={"username": "empty.test"}, headers=headers(admin)).status_code == 409
    assert (
        c.post(
            "/api/sys/users/" + ids["admin"] + "/convert-ad",
            json={"confirm_username": "admin.test"},
            headers=headers(admin),
        ).status_code
        == 403
    )
    assert (
        c.post(
            "/api/sys/users/" + ids["empty"] + "/convert-ad", json={"confirm_username": "wrong"}, headers=headers(admin)
        ).status_code
        == 400
    )
    converted = c.post(
        "/api/sys/users/" + ids["empty"] + "/convert-ad",
        json={"confirm_username": "empty.test"},
        headers=headers(admin),
    )
    assert converted.status_code == 200 and converted.json()["source"] == "ad" and converted.json()["role"] == "none"
    with Session(engine) as db:
        u = db.get(User, ids["empty"])
        assert u.directory_id == GUID_B and not u.password_hash and not u.mfa_secret
    with TestClient(create_app(settings), base_url=ORIGIN) as ad:
        login(ad, "ad.test", "only-fake-directory-password")
        assert ad.get("/api/work/links").status_code == 200
        # A config revision change invalidates every AD session even before next timed group check.
        changed = c.put(
            "/api/sys/ldap",
            json={**LDAP_FORM, "revision": 2, "enabled": False, "bind_password": None},
            headers=headers(admin),
        )
        assert changed.status_code == 200 and changed.json()["has_bind_password"]
        assert ad.get("/api/work/links").status_code == 401
    assert c.get("/api/sys/users").status_code == 200


def test_ad_unavailable_on_revalidation(env, monkeypatch):
    c, engine, settings, ids = env
    admin, _, _ = admin_login(c)
    fake, _ = configure_ad(c, admin, engine, settings, monkeypatch)
    with TestClient(create_app(settings), base_url=ORIGIN) as ad:
        state = login(ad, "ad.test", "only-fake-directory-password")
        with Session(engine) as db:
            sess = db.scalar(select(UserSession).where(UserSession.user_id == state["user"]["id"]))
            sess.directory_checked_at = now() - timedelta(minutes=16)
            db.commit()
        fake.online = False
        assert ad.get("/api/info").status_code == 401
    assert c.get("/api/sys/users").status_code == 200


@pytest.mark.skipif(os.getenv("LINKPROTECT_TEST_AD") != "1", reason="Fiktives Samba-Test-AD nicht gestartet.")
@pytest.mark.parametrize("security", ["ldaps", "starttls"])
def test_samba_ad_end_to_end(env, security):
    from pathlib import Path

    c, engine, settings, ids = env
    admin, _, _ = admin_login(c)
    ca = (Path(__file__).resolve().parents[2] / "deploy/test-ad/certs/ca.crt").read_text()
    form = {
        **LDAP_FORM,
        "host": "dc.testad.vamireo.test",
        "security": security,
        "base_dn": "DC=testad,DC=vamireo,DC=test",
        "bind_dn": "CN=svc-linkprotect,OU=Testkonten,DC=testad,DC=vamireo,DC=test",
        "bind_password": "Only-TestUser-2026!",
        "access_group_dn": "CN=VAMIREO-linkprotect,CN=Users,DC=testad,DC=vamireo,DC=test",
        "ca_certificates_pem": ca,
    }
    for bind_name in ("svc-linkprotect@testad.vamireo.test", "TESTAD\\svc-linkprotect", form["bind_dn"]):
        r = c.post("/api/sys/ldap/test", json={**form, "bind_dn": bind_name}, headers=headers(admin))
        assert r.status_code == 200, (bind_name, r.text)
        assert r.json()["group_found"] and r.json()["base_dn_found"]
    form["bind_dn"] = "svc-linkprotect@testad.vamireo.test"
    assert c.put("/api/sys/ldap", json=form, headers=headers(admin)).status_code == 200
    with TestClient(create_app(settings), base_url=ORIGIN) as directory_client:
        for name in ("direct.test", "nested.test"):
            result = login(directory_client, name, "Only-TestUser-2026!")
            assert result["user"]["source"] == "ad" and result["user"]["role"] == "none"
            assert directory_client.get("/api/sys/ldap").status_code == 403
            with Session(engine) as db:
                u = db.get(User, result["user"]["id"])
                assert u.directory_id and u.password_hash == ""
                sess = db.scalar(select(UserSession).where(UserSession.user_id == u.id))
                sess.directory_checked_at = now() - timedelta(minutes=16)
                db.commit()
            assert directory_client.get("/api/auth/session").status_code == 200
            assert directory_client.post("/api/auth/logout", headers=headers(result)).status_code == 200
        for name in ("denied.test", "disabled.test"):
            assert (
                directory_client.post(
                    "/api/auth/login", json={"username": name, "password": "Only-TestUser-2026!"}, headers=headers()
                ).status_code
                == 401
            )


# Kerberos API: actual parser and replay DB, fake native verifier in the unit test.
import base64
import struct

from app.authn import kerberos
from app.models import KerberosReplay

WINDOWS = "/api/auth/windows"


def fake_keytab(enctype=18, host="portal.example.org", realm="EXAMPLE.TEST"):
    def word(s):
        return struct.pack(">H", len(s)) + s.encode()

    key = b"f" * ({17: 16, 18: 32, 23: 16}.get(enctype, 32))
    record = (
        struct.pack(">H", 2)
        + word(realm)
        + word("HTTP")
        + word(host)
        + struct.pack(">IIBHH", 1, 0, 1, enctype, len(key))
        + key
        + struct.pack(">I", 257)
    )
    return b"\x05\x02" + struct.pack(">i", len(record)) + record


def test_keytab_parser():
    raw = fake_keytab()
    assert kerberos.parse_keytab(raw) == [
        {
            "principal": "HTTP/portal.example.org@EXAMPLE.TEST",
            "kvno": 257,
            "enctype": 18,
            "enctype_name": "AES256-SHA1",
            "strong": True,
        }
    ]
    assert not kerberos.parse_keytab(fake_keytab(23))[0]["strong"]
    # Heimdal adds flags after kvno32; MIT permits record padding and an EOF marker.
    padded = raw[:2] + struct.pack(">i", len(raw) - 6 + 4) + raw[6:] + b"\0" * 8
    assert kerberos.parse_keytab(padded) == kerberos.parse_keytab(raw)
    for bad in (raw[:-1], raw + b"x", b"\x05\x01", b"\x05\x02", raw[:10], b"\x05\x02" + struct.pack(">i", -100)):
        with pytest.raises(ValueError):
            kerberos.parse_keytab(bad)


def negotiate(c, token):
    return c.post(WINDOWS, headers={**headers(), "Authorization": "Negotiate " + base64.b64encode(token).decode()})


def test_windows_config_replay_access_and_revocation(env, monkeypatch, tmp_path):
    c, engine, settings, ids = env
    keytab = tmp_path / "http.keytab"
    monkeypatch.setenv("LINKPROTECT_KERBEROS_KEYTAB", str(keytab))
    assert c.get(WINDOWS + "/status").json() == {"enabled": False, "auto_login": False}
    assert c.post(WINDOWS, headers=headers()).status_code == 404
    assert c.get("/api/sys/kerberos").status_code == 401
    admin, _, _ = admin_login(c)
    fake, _ = configure_ad(c, admin, engine, settings, monkeypatch)
    form = {"enabled": True, "realm": "EXAMPLE.TEST", "auto_login": True, "revision": 1}
    assert c.put("/api/sys/kerberos", json=form, headers=headers(admin)).status_code == 400
    keytab.write_bytes(fake_keytab(23))
    r = c.put("/api/sys/kerberos", json=form, headers=headers(admin))
    assert r.status_code == 400 and "RC4" in r.text
    keytab.write_bytes(fake_keytab())
    assert c.put("/api/sys/kerberos", json={**form, "realm": "OTHER.TEST"}, headers=headers(admin)).status_code == 400
    r = c.put("/api/sys/kerberos", json=form, headers=headers(admin))
    assert r.status_code == 200, r.text
    assert r.json()["active"] and "ffffffff" not in r.text
    assert c.put("/api/sys/kerberos", json=form, headers=headers(admin)).status_code == 409
    assert c.get(WINDOWS + "/status").json() == {"enabled": True, "auto_login": True}
    assert c.post(WINDOWS, headers={"Origin": ORIGIN}).status_code == 400
    assert c.post(WINDOWS, headers={**headers(), "Origin": "https://other.example.org"}).status_code == 403
    r = c.post(WINDOWS, headers=headers())
    assert r.status_code == 401 and r.headers["www-authenticate"] == "Negotiate"
    assert negotiate(c, b"NTLMSSP\x00").status_code == 401
    assert c.post(WINDOWS, headers={**headers(), "Authorization": "Negotiate !!!"}).status_code == 401
    monkeypatch.setattr(
        kerberos, "accept", lambda tok, *args: ("empty.test" if tok == b"local" else "ad.test", b"mutual")
    )
    with TestClient(create_app(settings), base_url=ORIGIN) as ad:
        assert negotiate(ad, b"local").status_code == 401
        fake.member = False
        assert negotiate(ad, b"denied").status_code == 401
        fake.member = True
        assert negotiate(ad, b"denied").status_code == 401
        r = negotiate(ad, b"first")
        assert r.status_code == 200, r.text
        assert r.headers["www-authenticate"] == "Negotiate bXV0dWFs"
        result = r.json()
        assert (
            result["auth_method"] == "kerberos"
            and result["user"]["source"] == "ad"
            and result["user"]["role"] == "none"
        )
        assert ad.get("/api/sys/kerberos").status_code == 403
        assert ad.get("/api/auth/session").json()["auth_method"] == "kerberos"
        assert negotiate(ad, b"first").status_code == 401
        with Session(engine) as db:
            assert len(db.scalars(select(KerberosReplay)).all()) == 3
            assert all(len(e.token_hash) == 64 for e in db.scalars(select(KerberosReplay)))
        # LDAP password session is independent of Kerberos settings.
        with TestClient(create_app(settings), base_url=ORIGIN) as ldap:
            state = login(ldap, "ad.test", "only-fake-directory-password")
            assert state["auth_method"] == "ldap"
            assert (
                c.put(
                    "/api/sys/kerberos", json={**form, "enabled": False, "revision": 2}, headers=headers(admin)
                ).status_code
                == 200
            )
            assert ad.get("/api/auth/session").status_code == 401
            assert ldap.get("/api/auth/session").status_code == 200
        assert c.get("/api/sys/users").status_code == 200
        assert c.get(WINDOWS + "/status").json()["enabled"] is False
        assert c.post(WINDOWS, headers=headers()).status_code == 404


@pytest.mark.skipif(os.getenv("LINKPROTECT_TEST_AD") != "1", reason="Fiktives Samba-Test-AD nicht gestartet.")
def test_samba_kerberos_end_to_end(env, tmp_path, monkeypatch):
    from pathlib import Path

    c, engine, settings, ids = env
    admin, _, _ = admin_login(c)
    certs = Path(__file__).resolve().parents[2] / "deploy/test-ad/certs"
    realm = "TESTAD.VAMIREO.TEST"
    conf = tmp_path / "krb5.conf"
    conf.write_text(
        "[libdefaults]\n default_realm = " + realm + "\n dns_lookup_kdc = false\n dns_lookup_realm = false\n"
        " dns_canonicalize_hostname = false\n rdns = false\n udp_preference_limit = 1\n"
        " permitted_enctypes = aes256-cts-hmac-sha1-96 aes128-cts-hmac-sha1-96\n"
        "[realms]\n "
        + realm
        + " = {\n kdc = 127.0.0.1:16088\n }\n[domain_realm]\n portal.example.org = "
        + realm
        + "\n"
    )
    monkeypatch.setenv("KRB5_CONFIG", str(conf))
    monkeypatch.setenv("KRB5RCACHEDIR", str(tmp_path))
    monkeypatch.setenv("LINKPROTECT_KERBEROS_KEYTAB", str(certs / "http.keytab"))
    form = {
        **LDAP_FORM,
        "host": "dc.testad.vamireo.test",
        "base_dn": "DC=testad,DC=vamireo,DC=test",
        "bind_dn": "CN=svc-linkprotect,OU=Testkonten,DC=testad,DC=vamireo,DC=test",
        "bind_password": "Only-TestUser-2026!",
        "access_group_dn": "CN=VAMIREO-linkprotect,CN=Users,DC=testad,DC=vamireo,DC=test",
        "ca_certificates_pem": (certs / "ca.crt").read_text(),
    }
    assert c.put("/api/sys/ldap", json=form, headers=headers(admin)).status_code == 200
    r = c.put(
        "/api/sys/kerberos",
        json={"enabled": True, "realm": realm, "auto_login": True, "revision": 1},
        headers=headers(admin),
    )
    assert r.status_code == 200, r.text
    import gssapi
    from gssapi.raw import acquire_cred_with_password

    spnego = gssapi.OID.from_int_seq("1.3.6.1.5.5.2")
    krb5 = gssapi.OID.from_int_seq(kerberos.KRB5)

    def ticket(user):
        name = gssapi.Name(f"{user}@{realm}", gssapi.NameType.kerberos_principal)
        creds = acquire_cred_with_password(name, b"Only-TestUser-2026!", usage="initiate", mechs=[krb5, spnego]).creds
        ctx = gssapi.SecurityContext(
            name=gssapi.Name("HTTP@portal.example.org", gssapi.NameType.hostbased_service),
            creds=gssapi.Credentials(creds),
            usage="initiate",
            mech=spnego,
            flags=[gssapi.RequirementFlag.mutual_authentication],
        )
        return ctx, ctx.step()

    # First verify the native context independently so a regression reports its
    # specific phase, without logging any credential/key bytes.
    ctx, raw = ticket("direct.test")
    username, out = kerberos.accept(raw, "HTTP/portal.example.org@" + realm, realm)
    assert username == "direct.test" and out
    ctx.step(out)
    assert ctx.complete
    with TestClient(create_app(settings), base_url=ORIGIN) as ad:
        for name in ("direct.test", "nested.test"):
            ctx, raw = ticket(name)
            r = negotiate(ad, raw)
            assert r.status_code == 200, r.text
            result = r.json()
            assert (
                result["user"]["username"] == name
                and result["user"]["role"] == "none"
                and result["auth_method"] == "kerberos"
            )
            ctx.step(base64.b64decode(r.headers["www-authenticate"].split(" ", 1)[1]))
            assert ctx.complete
            assert negotiate(ad, raw).status_code == 401
            assert ad.get("/api/sys/users").status_code == 403
            assert ad.post("/api/auth/logout", headers=headers(result)).status_code == 200
        _, raw = ticket("denied.test")
        assert negotiate(ad, raw).status_code == 401
        assert negotiate(ad, b"NTLMSSP\x00").status_code == 401
        assert negotiate(ad, b"bad").status_code == 401
