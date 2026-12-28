import os
from datetime import timedelta

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app.config import Settings
from app.main import create_app
from app.models import Audit, Base, DailyStat, Link, Rule, now


@pytest.fixture()
def env(tmp_path):
    url = os.getenv("TEST_DATABASE_URL", f"sqlite:///{tmp_path / 'test.sqlite'}")
    settings = Settings(url, "https://portal.example.org", "c" * 64, b"s" * 32, Fernet.generate_key())
    engine = create_engine(url, hide_parameters=True)
    # TEST_DATABASE_URL must point to a dedicated disposable test DB.
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with TestClient(create_app(settings)) as client:
        yield client, engine
    Base.metadata.drop_all(engine)
    engine.dispose()


def registered(client, url="https://example.org/login?private=secret"):
    r = client.post("/api/gateway/links", json={"urls": [url]}, headers={"Authorization": "Bearer " + "c" * 64})
    assert r.status_code == 201
    assert "private" not in r.text and "example.org/login" not in r.text
    return {"token": r.json()["links"][0].split("#token=")[1]}


def test_flow(env):
    c, engine = env
    assert c.get("/api/health").status_code == 200
    assert c.post("/api/gateway/links", json={"urls": ["https://example.org"]}).status_code == 401
    token = registered(c)
    r = c.post("/api/link/status", json=token)
    assert r.json() == {"domain": "example[.]org", "status": "review"}
    assert r.headers["cache-control"] == "no-store"
    assert c.post("/api/link/release", json=token).status_code == 403
    assert c.post("/api/link/review", json=token).json()["status"] == "requested"
    assert c.post("/api/link/review", json=token).json()["status"] == "requested"
    with Session(engine) as db:
        link = db.scalars(select(Link)).one()
        assert b"secret" not in link.ciphertext
        assert len(db.scalars(select(Audit)).all()) == 1
        link.state = "approved"
        db.commit()
    assert c.post("/api/link/release", json=token).json()["url"] == "https://example.org/login?private=secret"
    with Session(engine) as db:
        db.add(Rule(host="example.org", action="deny"))
        db.commit()
    assert c.post("/api/link/release", json=token).status_code == 403
    assert c.post("/api/link/status", json=token).json()["status"] == "blocked"


def test_tampering_expiry_and_exact_domain(env):
    c, engine = env
    token = registered(c, "https://evil-example.org/")
    with Session(engine) as db:
        db.add(Rule(host="example.org", action="allow"))
        db.commit()
    assert c.post("/api/link/status", json=token).json()["status"] == "review"
    fake = {"token": ("0" if token["token"][0] != "0" else "1") + token["token"][1:]}
    assert c.post("/api/link/status", json=fake).status_code == 404
    with Session(engine) as db:
        link = db.scalars(select(Link)).one()
        link.expires_at = now() - timedelta(seconds=1)
        db.commit()
    assert c.post("/api/link/status", json=token).status_code == 404


def test_no_open_redirect_or_sensitive_error(env):
    c, _ = env
    assert c.get("/api/link/release?url=https://evil.org").status_code == 405
    res = c.post("/api/link/release", json={"token": "https://evil.org/secret"})
    assert res.status_code == 422 and "evil.org" not in res.text


def test_gateway_registers_all_links_of_a_mail(env):
    c, engine = env
    key = {"Authorization": "Bearer " + "c" * 64}
    urls = ["https://example.org/a", "https://127.0.0.1/", "javascript:alert(1)", "https://example.org/" + "x" * 5000]
    answer = c.post("/api/gateway/links", json={"urls": urls + ["https://example.org/" + "x" * 9000]}, headers=key)
    links = answer.json()["links"]
    # Order is kept; what cannot be protected comes back as null, so the gateway defangs it.
    assert [bool(link) for link in links] == [True, False, False, True, False]
    assert len({link for link in links if link}) == 2
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(Link)) == 2
        assert db.scalar(select(DailyStat.count).where(DailyStat.metric == "registered")) == 2
    assert c.post("/api/gateway/links", json={"urls": []}, headers=key).status_code == 422
    assert c.post("/api/gateway/links", json={"urls": ["https://example.org"] * 201}, headers=key).status_code == 422
