"""Every endpoint is either on the explicit list of open endpoints or declares its right."""

import re

import pytest

from app import authz
from app.deps import SIGNED_IN

OPEN = {
    "/api/health",
    "/api/gateway/register",  # gateway key
    "/api/link/status",  # signed reference
    "/api/link/review",
    "/api/link/release",
    "/api/auth/login",
    "/api/auth/windows/status",
    "/api/auth/windows",
    "/api/auth/session",  # own stage checks inside, covered by test_sys
    "/api/auth/password",
    "/api/auth/mfa/setup",
    "/api/auth/mfa/qr",
    "/api/auth/mfa/confirm",
    "/api/auth/mfa/verify",
    "/api/auth/logout",
    "/api/branding",
    "/api/branding/logo",
}


def walk(routes):
    for route in routes:
        inner = getattr(route, "original_router", None)
        if inner is not None:
            yield from walk(inner.routes)
        elif hasattr(route, "dependant"):
            yield route


def endpoints(app):
    for route in walk(app.routes):
        marks = [d.call.__authz__ for d in route.dependant.dependencies if hasattr(d.call, "__authz__")]
        for method in sorted(route.methods - {"HEAD", "OPTIONS"}):
            yield method, route.path, marks


def test_every_endpoint_declares_exactly_one_right(world):
    seen = set()
    for method, path, marks in endpoints(world.app):
        if path in OPEN:
            assert not marks, path
            seen.add(path)
        else:
            assert len(marks) == 1, f"{method} {path} ohne Rechteprüfung"
            if path.startswith("/api/sys/"):
                assert marks[0].startswith("sys."), path
            elif path.startswith("/api/work/"):
                assert marks[0] in authz.PERMISSIONS and not marks[0].startswith("sys."), path
            else:
                assert marks[0] == SIGNED_IN, path
    assert seen == OPEN


def url(path):
    return re.sub(r"\{[^}]+\}", "1", path)


def test_guards_reject_anonymous_and_wrong_role(world):
    anonymous = world.anonymous()
    admin = world.user("admin.test", "sys_admin")
    reviewer = world.user("review.test", "reviewer")
    nobody = world.user("nobody.test")
    checked = 0
    for method, path, marks in endpoints(world.app):
        if path in OPEN:
            continue
        anonymous.call(method, url(path), 401)
        if marks[0] == SIGNED_IN:
            continue
        nobody.call(method, url(path), 403)
        (reviewer if path.startswith("/api/sys/") else admin).call(method, url(path), 403)
        checked += 1
    assert checked > 40


def test_every_change_needs_origin_and_csrf(world):
    admin = world.user("admin.test", "sys_admin")
    for method, path, _ in endpoints(world.app):
        if path in OPEN or method == "GET" or not path.startswith("/api/sys/"):
            continue
        good = dict(admin.headers)
        admin.headers = {"Origin": "https://other.example.org", "X-CSRF-Token": good["X-CSRF-Token"]}
        admin.call(method, url(path), 403)
        admin.headers = {"Origin": good["Origin"], "X-CSRF-Token": "0" * 64}
        admin.call(method, url(path), 403)
        admin.headers = good


@pytest.mark.parametrize("permission", sorted(authz.PERMISSIONS))
def test_catalogue_is_enforced_somewhere(world, permission):
    assert any(permission in marks for _, _, marks in endpoints(world.app)), permission
