"""Shared fixture: application on a disposable database plus signed-in clients per role."""

import os
from dataclasses import dataclass

import pyotp
import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.authn import sessions
from app.authn.accounts import new_user
from app.authn.mfa import encrypt
from app.config import Settings
from app.main import create_app
from app.models import Base, Organization, Role, User

ORIGIN = "https://portal.example.org"
PASSWORD = "Example-only-temp!64"
GATEWAY = {"Authorization": "Bearer " + "c" * 64}


class Client:
    """Test client with a session created directly in the database (sign-in itself is tested in test_sys)."""

    def __init__(self, app, user_id="", token="", key=b"", secret=""):
        self.http = TestClient(app, base_url=ORIGIN)
        self.id = user_id
        self.secret = secret
        self.headers = {"Origin": ORIGIN}
        if token:
            self.http.cookies.set(sessions.COOKIE, token)
            self.headers["X-CSRF-Token"] = sessions.csrf(key, token)

    def call(self, method, path, expected=200, **kwargs):
        res = self.http.request(method, path, headers={**self.headers, **kwargs.pop("headers", {})}, **kwargs)
        assert res.status_code == expected, f"{method} {path}: {res.status_code} {res.text}"
        return res.json() if "json" in res.headers.get("content-type", "") else res

    def get(self, path, expected=200, **kw):
        return self.call("GET", path, expected, **kw)

    def post(self, path, json=None, expected=200, **kw):
        return self.call("POST", path, expected, json=json, **kw)

    def put(self, path, json=None, expected=200, **kw):
        return self.call("PUT", path, expected, json=json, **kw)

    def delete(self, path, expected=200, **kw):
        return self.call("DELETE", path, expected, **kw)


@dataclass
class World:
    app: object
    engine: object
    settings: Settings

    def db(self):
        return Session(self.engine, expire_on_commit=False)

    def user(self, name, role="none", *, email="", source="local", permissions=None, area="work") -> Client:
        secret = pyotp.random_base32()
        with self.db() as db:
            if permissions is not None:
                role = f"role-{name}"
                db.add(Role(id=role, name=role, area=area, permissions=permissions, builtin=False, revision=1))
                db.flush()
            user = new_user(name, name.title(), PASSWORD, role, email)
            user.password_change_required = False
            user.source = source
            user.mfa_secret = encrypt(secret, self.settings.encryption_key) if source == "local" else None
            db.add(user)
            db.flush()
            token, _ = sessions.create(db, user, "active")
            db.commit()
            return Client(self.app, user.id, token, self.settings.signing_key, secret)

    def anonymous(self) -> Client:
        return Client(self.app)

    def link(self, url="https://example.org/login?private=secret") -> str:
        res = TestClient(self.app).post("/api/gateway/register", json={"url": url}, headers=GATEWAY)
        assert res.status_code == 201
        return res.json()["portal_url"].split("#token=")[1]

    def get(self, model, key):
        with self.db() as db:
            return db.get(model, key)


@pytest.fixture()
def world(tmp_path):
    url = os.getenv("TEST_DATABASE_URL", f"sqlite:///{tmp_path / 'world.sqlite'}")
    settings = Settings(url, ORIGIN, "c" * 64, b"s" * 32, Fernet.generate_key())
    engine = create_engine(url, hide_parameters=True)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        db.add(Organization(id=1, name="Beispiel", short_name="", address="", phone="", email="", website=""))
        db.commit()
    app = create_app(settings)
    yield World(app, engine, settings)
    app.state.engine = None
    Base.metadata.drop_all(engine)
    engine.dispose()


__all__ = ["Client", "User", "World"]
