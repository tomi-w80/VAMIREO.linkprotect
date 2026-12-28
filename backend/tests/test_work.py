from datetime import timedelta

import pytest
from sqlalchemy import select

from app import service
from app.models import Audit, DailyStat, Link, LinkRequest, Notification, Rule, UrlDecision, now


def the_link(world):
    with world.db() as db:
        return db.scalars(select(Link)).first()


@pytest.mark.parametrize(
    "scheme,state,decision,rule,expected",
    [
        ("https", "new", None, None, "review"),
        ("https", "requested", None, None, "requested"),
        ("https", "approved", None, None, "approved"),
        ("https", "new", "allow", None, "approved"),
        ("https", "new", None, "allow", "approved"),
        ("https", "approved", "allow", "deny", "blocked"),
        ("https", "new", "deny", "allow", "blocked"),
        ("https", "denied", "allow", "allow", "blocked"),
        ("http", "approved", "allow", "allow", "blocked"),
        ("http", "new", None, None, "blocked"),
    ],
)
def test_precedence(world, scheme, state, decision, rule, expected):
    token = world.link(f"{scheme}://example.org/x")
    with world.db() as db:
        link = db.scalars(select(Link)).one()
        link.state = state
        if decision:
            db.add(UrlDecision(url_hash=link.url_hash, host=link.host, action=decision))
        if rule:
            db.add(Rule(host=link.host, action=rule))
        db.commit()
    got = world.anonymous().post("/api/link/status", {"token": token})
    assert got["status"] == expected
    world.anonymous().post("/api/link/release", {"token": token}, 200 if expected == "approved" else 403)


def test_expired_allow_locks_again_and_expired_deny_no_longer_counts(world):
    token = world.link()
    with world.db() as db:
        link = db.scalars(select(Link)).one()
        past = now() - timedelta(minutes=1)
        db.add(UrlDecision(url_hash=link.url_hash, host=link.host, action="allow", expires_at=past))
        db.add(Rule(host=link.host, action="allow", expires_at=past))
        db.commit()
    assert world.anonymous().post("/api/link/status", {"token": token})["status"] == "review"
    world.anonymous().post("/api/link/release", {"token": token}, 403)


def test_request_decide_notify(world):
    first, second = world.link(), world.link()
    other = world.link("https://example.org/other")
    reviewer = world.user("review.test", "reviewer")
    person = world.user("person.test")
    admin = world.user("admin.test", "sys_admin")

    assert person.post("/api/link/review", {"token": first}) == {
        "domain": "example[.]org",
        "status": "requested",
        "notify": True,
    }
    # Anonymous requests still work, Sys accounts are never recorded as requesters.
    assert world.anonymous().post("/api/link/review", {"token": second})["notify"] is False
    assert admin.post("/api/link/review", {"token": other})["notify"] is False

    bell = reviewer.get("/api/me/notifications")
    # One hint per target: the second reference to the same URL stays silent.
    assert bell["unread"] == 2 and all("example[.]org" in i["text"] for i in bell["items"])
    assert admin.get("/api/me/notifications")["unread"] == 0

    page = reviewer.get("/api/work/links?status=requested")
    assert page["total"] == 3
    mine = next(i for i in page["items"] if i["requested_by"])
    assert mine["requested_by"] == ["Person.Test"] and "login" not in str(page)

    assert reviewer.post(f"/api/work/links/{mine['id']}/inspect")["defanged_url"].startswith("hxxps://example[.]org/")
    reviewer.post(f"/api/work/links/{mine['id']}/decision", {"decision": "approve", "days": 31}, 400)
    assert (
        reviewer.post(f"/api/work/links/{mine['id']}/decision", {"decision": "approve", "days": 3, "note": "ok"})[
            "status"
        ]
        == "approved"
    )
    # The decision covers every reference to this URL, not other addresses of the domain.
    for token, expected in ((first, "approved"), (second, "approved"), (other, "requested")):
        assert world.anonymous().post("/api/link/status", {"token": token})["status"] == expected
    assert world.anonymous().post("/api/link/release", {"token": second})["url"].startswith("https://example.org/")

    note = person.get("/api/me/notifications")["items"][0]
    assert note["kind"] == "review_decided" and "freigegeben" in note["text"]
    asked = person.get("/api/me/requests")
    assert [r["status"] for r in asked] == ["approved"] and asked[0]["portal_url"].endswith(first)

    listed = reviewer.get("/api/work/decisions")["items"]
    assert listed[0]["note"] == "ok" and listed[0]["decided_by"] == "Review.Test" and listed[0]["expires_at"]
    reviewer.delete("/api/work/decisions/" + listed[0]["id"])
    reviewer.delete("/api/work/decisions/" + listed[0]["id"], 404)
    assert world.anonymous().post("/api/link/status", {"token": first})["status"] == "review"


def test_plain_http_and_blocked_domain_cannot_be_approved(world):
    world.link("http://example.org/")
    reviewer = world.user("review.test", "reviewer")
    path = f"/api/work/links/{the_link(world).id}/decision"
    reviewer.post(path, {"decision": "approve"}, 400)
    with world.db() as db:
        db.scalars(select(Link)).one().scheme = "https"
        db.add(Rule(host="example.org", action="deny"))
        db.commit()
    assert "Regel" in reviewer.post(path, {"decision": "approve"}, 400)["detail"]


def test_fine_grained_rights(world):
    world.link()
    ident = the_link(world).id
    viewer = world.user("view.test", permissions=["link.read"])
    assert viewer.get("/api/work/links")["total"] == 1
    assert viewer.get("/api/work/overview")["status"]["review"] == 1
    assert viewer.get("/api/work/overview")["approval_days"] == {"default": 7, "max": 30}
    viewer.post(f"/api/work/links/{ident}/inspect", expected=403)
    viewer.post(f"/api/work/links/{ident}/decision", {"decision": "deny"}, 403)
    viewer.get("/api/work/rules", 403)
    viewer.get("/api/work/stats", 403)


def test_rules(world):
    reviewer = world.user("review.test", "reviewer")
    token = world.link()
    created = reviewer.put(
        "/api/work/rules", {"host": "Example[.]org", "action": "allow", "note": "Partner", "days": 5}
    )
    assert created["host"] == "example.org" and created["expires_at"] and created["created_by"] == "Review.Test"
    assert world.anonymous().post("/api/link/status", {"token": token})["status"] == "approved"
    reviewer.put("/api/work/rules", {"host": "example.org", "action": "deny"})
    assert reviewer.get("/api/work/rules?action=deny")["total"] == 1
    assert world.anonymous().post("/api/link/status", {"token": token})["status"] == "blocked"
    reviewer.put("/api/work/rules", {"host": "*.example.org", "action": "allow"}, 400)
    reviewer.put("/api/work/rules", {"host": "10.0.0.1", "action": "allow"}, 400)
    result = reviewer.post("/api/work/rules/import", {"hosts": ["bad.example", "example.org", "x y", "b.example.net"]})
    assert result == {"added": 2, "existing": 1, "invalid": 1}
    assert reviewer.get("/api/work/rules?domain=example")["total"] == 3
    reviewer.delete("/api/work/rules/example.org")
    reviewer.delete("/api/work/rules/example.org", 404)
    events = [e["event"] for e in reviewer.get("/api/work/audit")["items"]]
    assert events == ["rule_remove", "rules_imported", "rule_deny", "rule_allow"]


def test_statistics_without_personal_data(world):
    token = world.link()
    world.link()
    person = world.user("person.test")
    person.post("/api/link/review", {"token": token})
    stats = world.user("stats.test", permissions=["stats.read"]).get("/api/work/stats?days=30")
    assert stats["totals"] == {"registered": 2, "requested": 1, "approved": 0, "denied": 0, "released": 0}
    assert len(stats["series"]) == 30 and stats["series"][-1]["registered"] == 2
    assert stats["top_domains"] == [{"domain": "example[.]org", "count": 2}]
    assert set(DailyStat.__table__.columns.keys()) == {"day", "metric", "count"}


def test_purge_removes_request_with_link(world):
    token = world.link()
    person = world.user("person.test")
    person.post("/api/link/review", {"token": token})
    with world.db() as db:
        db.scalars(select(Link)).one().expires_at = now() - timedelta(seconds=1)
        db.commit()
        assert service.purge(db)["links"] == 1
        db.commit()
    if world.engine.dialect.name == "postgresql":
        with world.db() as db:
            assert not db.scalars(select(LinkRequest)).all()
    assert person.get("/api/me/requests") == []


def test_sys_log_contains_no_link_data(world):
    token = world.link()
    reviewer = world.user("review.test", "reviewer")
    world.anonymous().post("/api/link/review", {"token": token})
    reviewer.post(f"/api/work/links/{the_link(world).id}/decision", {"decision": "deny"})
    admin = world.user("admin.test", "sys_admin")
    assert admin.get("/api/sys/audit")["items"] == []
    work = reviewer.get("/api/work/audit?actor=review")
    assert work["total"] == 1 and work["items"][0]["actor"] == "review.test"
    with world.db() as db:
        assert "secret" not in str([(a.subject, a.details) for a in db.scalars(select(Audit))])
        assert "secret" not in str([n.text for n in db.scalars(select(Notification))])
