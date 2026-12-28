import io
from datetime import timedelta

import pyotp
import pytest
from PIL import Image
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError

import app.sys_api
from app import maintenance, settings_store
from app.models import Audit, Link, Notification, Role, User, UserSession, now


def role(name="Prüfung klein", area="work", permissions=("link.read",), **extra):
    return {"name": name, "area": area, "permissions": list(permissions), **extra}


def test_custom_role_lifecycle(world):
    admin = world.user("admin.test", "sys_admin")
    person = world.user("person.test")
    created = admin.post("/api/sys/roles", role(), 201)
    admin.post("/api/sys/roles", role(), 409)
    admin.post("/api/sys/roles", role("Gemischt", permissions=["link.read", "sys.users.read"]), 400)
    admin.post("/api/sys/roles", role("Unbekannt", permissions=["link.unknown"]), 400)
    admin.put("/api/sys/users/" + person.id, {"role": created["id"], "active": True})
    admin.delete("/api/sys/roles/" + created["id"], 409)
    assert "link.read" in world.user("fresh.test", created["id"]).get("/api/auth/session")["permissions"]
    path = "/api/sys/roles/" + created["id"]
    changed = admin.put(path, role(permissions=["link.read", "stats.read"], revision=1))
    assert changed["revision"] == 2 and changed["permissions"] == ["link.read", "stats.read"]
    admin.put(path, role(revision=1), 409)
    admin.put(path, role(area="sys", permissions=[], revision=2), 400)
    for fixed in ("none", "sys_admin"):
        admin.put("/api/sys/roles/" + fixed, role(revision=1), 403)
    admin.delete("/api/sys/roles/reviewer", 403)
    log = admin.get("/api/sys/audit?event=role_changed")["items"][0]
    assert log["details"]["permissions"]["nachher"] == ["link.read", "stats.read"]


def test_no_escalation_by_limited_admin(world):
    boss = world.user("admin.test", "sys_admin")
    helper = world.user("helper.test", permissions=["sys.users.read", "sys.users.write", "sys.roles.write"], area="sys")
    person = world.user("person.test")
    # Neither hand out nor create, nor take over more Sys rights than one holds.
    helper.put("/api/sys/users/" + person.id, {"role": "sys_admin", "active": True}, 403)
    helper.put("/api/sys/users/" + boss.id, {"role": "none", "active": False}, 403)
    helper.post(f"/api/sys/users/{boss.id}/reset-password", expected=403)
    helper.post(f"/api/sys/users/{boss.id}/reset-mfa", expected=403)
    helper.post("/api/sys/roles", role("Mehr", "sys", ["sys.ldap.write"]), 403)
    helper.put("/api/sys/roles/role-helper.test", role("Selbst", "sys", ["sys.users.read"], revision=1), 403)
    helper.put("/api/sys/users/" + helper.id, {"role": "none", "active": True}, 403)
    options = {o["id"]: o["grantable"] for o in helper.get("/api/sys/roles/options")}
    assert options["reviewer"] and not options["sys_admin"]
    # Domain roles may be assigned, but an administrator never holds them.
    helper.put("/api/sys/users/" + person.id, {"role": "reviewer", "active": True})
    helper.get("/api/work/links", 403)


def test_directory_account_never_gets_sys_rights(world):
    admin = world.user("admin.test", "sys_admin")
    person = world.user("person.test", source="ad")
    admin.put("/api/sys/users/" + person.id, {"role": "sys_admin", "active": True}, 400)
    custom = admin.post("/api/sys/roles", role("Klein", "sys", ["sys.audit.read"]), 201)
    admin.put("/api/sys/users/" + person.id, {"role": custom["id"], "active": True}, 400)
    with world.db() as db:
        db.get(User, person.id).role = "sys_admin"
        db.commit()
        assert app.authz.permissions(db, db.get(User, person.id)) == frozenset()


def test_password_and_mfa_reset(world):
    admin = world.user("admin.test", "sys_admin")
    person = world.user("person.test")
    password = admin.post(f"/api/sys/users/{person.id}/reset-password")["password"]
    person.get("/api/me/profile", 401)
    login = {"username": "person.test", "password": password}
    fresh = world.anonymous()
    state = fresh.post("/api/auth/login", login, headers={"X-VAMIREO-Login": "1"})
    assert state["stage"] == "password_change"
    assert admin.post(f"/api/sys/users/{person.id}/reset-mfa")["mfa"] is False
    admin.post(f"/api/sys/users/{admin.id}/reset-mfa", expected=403)
    events = {e["event"] for e in admin.get("/api/sys/audit")["items"]}
    assert {"password_reset", "mfa_reset"} <= events
    assert password not in str(admin.get("/api/sys/audit"))


def test_settings_apply_and_are_logged(world):
    admin = world.user("admin.test", "sys_admin")
    current = admin.get("/api/sys/settings")
    assert current["public_url"] == "https://portal.example.org" and current["link_ttl_days"] == 7
    form = {k: v for k, v in current.items() if k != "public_url"} | {
        "link_ttl_days": 30,
        "session_idle_minutes": 5,
        "vamireo_apps": [
            {"name": "VAMIREO.doku", "url": "https://doku.example.org"},
            {"name": "Ohne Adresse", "url": ""},
        ],
    }
    saved = admin.put("/api/sys/settings", form)
    assert [a["name"] for a in saved["vamireo_apps"]] == ["VAMIREO.doku"]
    admin.put("/api/sys/settings", form, 409)
    for bad in (
        {"vamireo_apps": [{"name": "x", "url": "http://doku.example.org"}]},
        {"vamireo_apps": [{"name": "x", "url": "javascript:alert(1)"}]},
        {"link_ttl_days": 0},
    ):
        admin.put("/api/sys/settings", form | {"revision": saved["revision"]} | bad, 422)
    admin.put("/api/sys/settings", form | {"revision": 1, "approval_default_days": 60}, 400)
    assert world.user("person.test").get("/api/me/apps")[0]["url"] == "https://doku.example.org"
    world.link()
    with world.db() as db:
        link = db.scalars(select(Link)).one()
        assert timedelta(days=29) < link.expires_at.replace(tzinfo=now().tzinfo) - now() <= timedelta(days=30)
    entry = admin.get("/api/sys/audit?event=settings_updated")["items"][0]
    assert entry["details"]["link_ttl_days"] == {"vorher": 7, "nachher": 30}


def test_background_polling_does_not_extend_session(world):
    person = world.user("person.test")
    with world.db() as db:
        sess = db.scalars(select(UserSession)).one()
        sess.idle_until = short = now() + timedelta(minutes=3)
        db.commit()
    person.get("/api/me/notifications", headers={"X-VAMIREO-Background": "1"})
    with world.db() as db:
        assert abs(db.scalars(select(UserSession)).one().idle_until.replace(tzinfo=short.tzinfo) - short) < timedelta(
            1e-9
        )
    person.get("/api/me/notifications")
    with world.db() as db:
        assert db.scalars(select(UserSession)).one().idle_until.replace(tzinfo=short.tzinfo) > short


def test_audit_is_append_only_except_retention(world):
    if world.engine.dialect.name != "postgresql":
        pytest.skip("Trigger nur auf PostgreSQL")
    with world.db() as db:
        db.add(Audit(event="old", subject="x", created_at=now() - timedelta(days=5000)))
        db.add(Audit(event="new", subject="x"))
        db.commit()
    for statement in ("UPDATE audit SET event='x'", "DELETE FROM audit", "TRUNCATE audit"):
        with world.db() as db, pytest.raises(DBAPIError):
            db.execute(text(statement))
    with world.db() as db:
        assert maintenance.cleanup(db)["audit"] == 1
        assert [a.event for a in db.scalars(select(Audit))] == ["new"]
    with world.db() as db, pytest.raises(DBAPIError):
        db.execute(text("DELETE FROM audit"))


def test_cleanup_honours_retention(world):
    person = world.user("person.test")
    with world.db() as db:
        old = now() - timedelta(days=200)
        db.add(Notification(user_id=person.id, kind="review_decided", text="a", created_at=old, read_at=old))
        db.add(Notification(user_id=person.id, kind="review_decided", text="b", created_at=old))
        db.commit()
        assert maintenance.cleanup(db)["notifications"] == 1


def test_own_second_factor_renewal(world):
    person = world.user("person.test")
    person.post("/api/me/mfa/start", {"code": "000000"}, 400)
    code = pyotp.TOTP(person.secret).now()
    key = person.post("/api/me/mfa/start", {"code": code})["manual_key"]
    person.post("/api/me/mfa/start", {"code": code}, 400)  # single use
    assert person.get("/api/me/mfa/qr").headers["content-type"] == "image/png"
    # The old factor stays in force until the new one is confirmed.
    person.post("/api/me/mfa/confirm", {"code": "000000"}, 400)
    codes = person.post("/api/me/mfa/confirm", {"code": pyotp.TOTP(key).now()})["recovery_codes"]
    assert len(codes) == 10
    person.get("/api/me/mfa/qr", 404)
    renewed = person.post("/api/me/mfa/recovery-codes", {"code": codes[0]})["recovery_codes"]
    person.post("/api/me/mfa/recovery-codes", {"code": codes[1]}, 400)
    assert set(renewed).isdisjoint(codes)


def test_avatar(world, monkeypatch):
    monkeypatch.setattr(app.sys_api, "scan", lambda data: None)
    person, other = world.user("person.test"), world.user("other.test")
    picture = io.BytesIO()
    Image.new("RGB", (32, 32), "navy").save(picture, "JPEG")
    version = person.call("PUT", "/api/me/avatar", content=picture.getvalue())["avatar_version"]
    assert version and other.get("/api/me/avatars/" + person.id).content.startswith(b"\x89PNG")
    person.call("PUT", "/api/me/avatar", 400, content=b"<svg onload=alert(1)>")
    person.call("PUT", "/api/me/avatar", 413, content=b"x" * (1024 * 1024 + 1))
    person.delete("/api/me/avatar")
    other.get("/api/me/avatars/" + person.id, 404)


def test_notifications_are_private(world):
    one, two = world.user("one.test"), world.user("two.test")
    with world.db() as db:
        db.add(Notification(user_id=one.id, kind="review_decided", text="a"))
        db.commit()
    ident = one.get("/api/me/notifications")["items"][0]["id"]
    assert two.get("/api/me/notifications")["items"] == []
    two.post(f"/api/me/notifications/{ident}/read", expected=404)
    one.post(f"/api/me/notifications/{ident}/read")
    assert one.get("/api/me/notifications")["unread"] == 0


def test_info_for_everyone(world):
    info = world.user("person.test").get("/api/info")
    assert info["version"].count(".") == 2 and "helpdesk" in info


def test_corrupt_or_foreign_role_permissions_are_ignored(world):
    person = world.user("person.test", permissions=["link.read"])
    with world.db() as db:
        db.get(Role, "role-person.test").permissions = ["link.read", "sys.users.write", "nope"]
        db.commit()
    assert person.get("/api/auth/session")["permissions"] == ["link.read"]
    assert settings_store.SystemSettings().audit_retention_months >= 3
