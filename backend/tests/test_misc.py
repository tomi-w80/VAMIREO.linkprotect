"""Logging, address limits, command line and worker wiring."""

import json
import logging

import pytest
from sqlalchemy import select

from app import cli, logs, worker
from app.config import Settings
from app.models import Audit, Link, Rule, User


def test_request_log_has_no_personal_data(world, caplog):
    person = world.user("person.test")
    with caplog.at_level(logging.INFO, logger="linkprotect.request"):
        person.get("/api/me/avatars/geheime-kennung?name=Erika", 404)
        world.link()
    lines = [json.loads(logs.JsonFormatter().format(r)) for r in caplog.records if r.name == "linkprotect.request"]
    assert lines[0]["route"] == "/api/me/avatars/{user_id}" and lines[0]["status"] == 404 and lines[0]["request_id"]
    assert not any(word in json.dumps(lines) for word in ("geheime", "Erika", "person", "example", "testclient"))


def test_exception_text_is_not_logged():
    try:
        raise ValueError("https://example.org/geheim")
    except ValueError:
        record = logging.LogRecord("x", logging.ERROR, "", 0, "Fehler", (), __import__("sys").exc_info())
    text = logs.JsonFormatter().format(record)
    assert "geheim" not in text and json.loads(text)["error"] == "ValueError"


def test_real_ip_only_when_configured(world):
    login = {"username": "x", "password": "y"}
    # Header is ignored by default: all attempts count for the same address.
    codes = [
        world.anonymous().http.post(
            "/api/auth/login",
            json=login | {"username": f"user{i}"},
            headers={"Origin": world.settings.public_url, "X-VAMIREO-Login": "1", "X-Real-IP": f"10.0.0.{i}"},
        )
        for i in range(62)
    ]
    assert [c.status_code for c in codes].count(429) == 2


@pytest.fixture()
def command(world, monkeypatch):
    monkeypatch.setattr(Settings, "from_env", classmethod(lambda cls: world.settings))

    def run(*args):
        monkeypatch.setattr("sys.argv", ["cli", *args])
        cli.main()

    return run


def test_command_line(world, command, capsys):
    command("bootstrap-admin", "--username", "erste.admin")
    assert "Startpasswort" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        command("bootstrap-admin")
    world.link()
    ident = world.engine.connect().scalar(select(Link.id))
    command("approve", ident)
    command("list")
    out = capsys.readouterr().out
    assert "approved" in out and "secret" not in out
    command("rule", "deny", "example.org")
    with pytest.raises(SystemExit):
        command("approve", ident)
    command("rule", "remove", "example.org")
    command("reset-mfa", "erste.admin")
    command("reset-password", "erste.admin")
    assert "Startpasswort" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        command("reset-mfa", "unbekannt")
    command("purge")
    with world.db() as db:
        assert db.scalars(select(User)).one().password_change_required
        assert not db.scalars(select(Rule)).all()
        assert {"mfa_reset", "password_reset"} <= {a.event for a in db.scalars(select(Audit))}


def test_worker_tasks_run(world, monkeypatch):
    monkeypatch.setattr(worker, "_context", lambda: (world.settings, world.db))
    scheduled = {e["task"] for e in worker.celery_app.conf.beat_schedule.values()}
    assert scheduled <= set(worker.celery_app.tasks)
    for task in (worker.mail_dispatch, worker.cleanup, worker.release_notify):
        task()
