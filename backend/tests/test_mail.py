"""Mail queue against a local SMTP server with a throw-away CA (simulation, no real mail service)."""

import datetime as dt
import socket
import ssl

import pytest
from aiosmtpd.controller import Controller
from aiosmtpd.smtp import AuthResult
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID
from sqlalchemy import select

from app.mail import outbox, release_notes, templates
from app.models import MailMessage, Notification, User, now

PASSWORD = "smtp-Example-only!"


def certificate(tmp_path, host="localhost"):
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Test-CA")])
    start = dt.datetime.now(dt.UTC) - dt.timedelta(days=1)
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(start)
        .not_valid_after(start + dt.timedelta(days=30))
        .add_extension(x509.SubjectAlternativeName([x509.DNSName(host)]), critical=False)
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
        .sign(key, hashes.SHA256())
    )
    pem = cert.public_bytes(serialization.Encoding.PEM)
    (tmp_path / "cert.pem").write_bytes(pem)
    (tmp_path / "key.pem").write_bytes(
        key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
    )
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(tmp_path / "cert.pem", tmp_path / "key.pem")
    return pem.decode(), ctx


class Inbox:
    def __init__(self):
        self.messages = []
        self.reject = False

    async def handle_DATA(self, server, session, envelope):
        if self.reject:
            return "451 try again later"
        self.messages.append((envelope.rcpt_tos, envelope.content.decode()))
        return "250 OK"


def authenticate(server, session, envelope, mechanism, data):
    return AuthResult(success=data.login == b"mailer" and data.password == PASSWORD.encode(), handled=False)


@pytest.fixture()
def server(tmp_path):
    pem, ctx = certificate(tmp_path)
    inbox = Inbox()
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    controller = Controller(
        inbox,
        hostname="127.0.0.1",
        port=port,
        tls_context=ctx,
        require_starttls=True,
        authenticator=authenticate,
        auth_required=True,
    )
    controller.start()
    inbox.port = port
    inbox.pem = pem
    yield inbox
    controller.stop()


def form(server, **extra):
    return {
        "enabled": True,
        "host": "localhost",
        "port": server.port,
        "security": "starttls",
        "username": "mailer",
        "password": PASSWORD,
        "from_address": "linkprotect@example.org",
        "from_name": "Linkschutz",
        "reply_to": "",
        "ca_certificates_pem": server.pem,
        "max_attempts": 2,
        "revision": 1,
    } | extra


def due(world):
    """Moves retries into the present."""
    with world.db() as db:
        for m in db.scalars(select(MailMessage).where(MailMessage.status == "pending")):
            m.next_attempt_at = now()
        db.commit()


def dispatch(world):
    with world.db() as db:
        return outbox.dispatch_due(db, world.settings.encryption_key)


def test_configuration_and_test_mail(world, server):
    admin = world.user("admin.test", "sys_admin")
    test = {"recipient": "pruefung@example.org"}
    admin.post("/api/sys/mail/test", test | {"config": form(server)})
    assert server.messages[0][0] == ["pruefung@example.org"]
    for change, word in (
        ({"password": "falsch"}, "Anmeldung"),
        ({"ca_certificates_pem": ""}, "Zertifikat"),
        ({"host": "127.0.0.1"}, "Zertifikat"),  # certificate is issued for another name
        ({"security": "tls"}, "Verschlüsselte Verbindung"),
        ({"port": 1}, "nicht erreichbar"),
    ):
        answer = admin.post("/api/sys/mail/test", test | {"config": form(server, **change)}, 400)
        assert word in answer["detail"], answer
        assert PASSWORD not in answer["detail"]
    admin.post("/api/sys/mail/test", {"recipient": "a@b.de\nBcc: x@y.de", "config": form(server)}, 400)
    saved = admin.put("/api/sys/mail", form(server))
    assert saved["has_password"] and "password" not in saved
    admin.put("/api/sys/mail", form(server), 409)
    # Without a new password the stored one stays.
    kept = admin.put("/api/sys/mail", form(server, revision=2, password=None))
    assert kept["has_password"]
    assert PASSWORD not in str(admin.get("/api/sys/audit"))
    admin.put("/api/sys/mail", form(server, revision=3, from_address="kein mail"), 400)


def test_internal_relay_needs_confirmation_and_never_logs_in(world):
    admin = world.user("admin.test", "sys_admin")
    inbox = Inbox()
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        inbox.port = probe.getsockname()[1]
    inbox.pem = ""
    controller = Controller(inbox, hostname="127.0.0.1", port=inbox.port)
    controller.start()
    try:
        test = {"recipient": "pruefung@example.org"}
        relay = {"security": "none", "username": "", "password": ""}
        answer = admin.post("/api/sys/mail/test", test | {"config": form(inbox, **relay)}, 400)
        assert "internen Netz" in answer["detail"]
        relay["confirm_unencrypted"] = True
        for login in ({"username": "mailer"}, {"password": PASSWORD}):
            answer = admin.post("/api/sys/mail/test", test | {"config": form(inbox, **relay | login)}, 400)
            assert "keine Anmeldung" in answer["detail"]
        # Without TLS on offer, STARTTLS must fail instead of falling back.
        plain = form(inbox, username="", password="", ca_certificates_pem="")
        assert "kein STARTTLS" in admin.post("/api/sys/mail/test", test | {"config": plain}, 400)["detail"]
        assert not inbox.messages
        admin.post("/api/sys/mail/test", test | {"config": form(inbox, **relay)})
        assert inbox.messages[0][0] == ["pruefung@example.org"]
        # Credentials of an earlier encrypted setup are removed.
        assert admin.put("/api/sys/mail", form(inbox))["has_password"]
        saved = admin.put("/api/sys/mail", form(inbox, revision=2, **relay | {"password": None}))
        assert saved["security"] == "none" and not saved["has_password"]
        world.user("review.test", "reviewer", email="pruefung@example.org")
        world.anonymous().post("/api/link/review", {"token": world.link()})
        assert dispatch(world)["sent"] == 1 and len(inbox.messages) == 2
    finally:
        controller.stop()


def test_queue_delivery_and_preferences(world, server):
    admin = world.user("admin.test", "sys_admin")
    admin.put("/api/sys/mail", form(server))
    reviewer = world.user("review.test", "reviewer", email="pruefung@example.org")
    muted = world.user("muted.test", "reviewer", email="stumm@example.org")
    muted.put("/api/me/mail-prefs", {"mail_prefs": {"review_requested": False, "unknown": True}})
    person = world.user("person.test", email="person@example.org")
    token = world.link("https://ziel.example.net/pfad?private=secret")
    person.post("/api/link/review", {"token": token})
    assert dispatch(world)["sent"] == 1 and dispatch(world)["sent"] == 0
    recipients, content = server.messages[0]
    assert recipients == ["pruefung@example.org"]
    # Mails carry no link data at all.
    assert "ziel.example" not in content and "secret" not in content
    ident = reviewer.get("/api/work/links")["items"][0]["id"]
    reviewer.post(f"/api/work/links/{ident}/decision", {"decision": "deny"})
    dispatch(world)
    assert server.messages[1][0] == ["person@example.org"]
    log = admin.get("/api/sys/mail/log?status=sent&recipient=person")
    assert log["total"] == 1 and "body" not in log["items"][0]
    admin.post(f"/api/sys/mail/log/{log['items'][0]['id']}/resend")
    assert dispatch(world)["sent"] == 1
    helper = world.user("helper.test", permissions=["sys.mail.log"], area="sys")
    helper.get(f"/api/sys/mail/log/{log['items'][0]['id']}/content", 403)
    assert "gesperrt" in admin.get(f"/api/sys/mail/log/{log['items'][0]['id']}/content")["body"]


def test_review_mail_to_shared_address(world, server):
    admin = world.user("admin.test", "sys_admin")
    admin.put("/api/sys/mail", form(server))
    reviewer = world.user("review.test", "reviewer", email="pruefung@example.org")

    def configure(**values):
        current = admin.get("/api/sys/settings")
        current.pop("public_url")
        return admin.put("/api/sys/settings", current | values)

    def ask(url):
        before = len(server.messages)
        world.anonymous().post("/api/link/review", {"token": world.link(url)})
        dispatch(world)
        return sorted(m[0][0] for m in server.messages[before:])

    current = admin.get("/api/sys/settings")
    current.pop("public_url")
    for bad in ("", "kein-postfach", "a@example.org, b@example.org", "a@example.org\nBcc: b@example.org"):
        admin.put("/api/sys/settings", current | {"review_mail_to": "shared", "review_mail_address": bad}, 400)
    admin.put("/api/sys/settings", current | {"review_mail_to": "alle"}, 422)

    assert ask("https://eins.example.org/") == ["pruefung@example.org"]
    configure(review_mail_to="shared", review_mail_address=" ticket@example.org ")
    assert ask("https://zwei.example.org/") == ["ticket@example.org"]
    content = server.messages[-1][1]
    assert "zwei.example" not in content
    configure(review_mail_to="both")
    assert ask("https://drei.example.org/") == ["pruefung@example.org", "ticket@example.org"]
    configure(review_mail_address="Pruefung@example.org")  # nobody gets the same mail twice
    assert ask("https://vier.example.org/") == ["Pruefung@example.org"]
    # The bell does not depend on the mail setting.
    assert reviewer.get("/api/me/notifications")["unread"] == 4
    kinds = {k["kind"]: k["shared"] for k in reviewer.get("/api/me/profile")["mail_kinds"]}
    assert kinds == {"review_requested": False, "review_decided": False}
    configure(review_mail_to="shared")
    kinds = {k["kind"]: k["shared"] for k in reviewer.get("/api/me/profile")["mail_kinds"]}
    assert kinds == {"review_requested": True, "review_decided": False}


def test_retry_then_failed_with_hint_to_admin(world, server):
    admin = world.user("admin.test", "sys_admin")
    admin.put("/api/sys/mail", form(server))
    world.user("review.test", "reviewer", email="pruefung@example.org")
    world.anonymous().post("/api/link/review", {"token": world.link()})
    server.reject = True
    assert dispatch(world)["retry"] == 1
    assert dispatch(world) == {"sent": 0, "retry": 0, "failed": 0}  # waits before the next attempt
    due(world)
    assert dispatch(world)["failed"] == 1
    assert admin.get("/api/me/notifications")["items"][0]["kind"] == "mail_failed"
    row = admin.get("/api/sys/mail/log?status=failed")["items"][0]
    assert "451" in row["last_error"]
    server.reject = False
    admin.post(f"/api/sys/mail/log/{row['id']}/resend")
    admin.post(f"/api/sys/mail/log/{row['id']}/resend", expected=409)
    assert dispatch(world)["sent"] == 1


def test_nothing_is_queued_while_disabled(world):
    world.user("review.test", "reviewer", email="pruefung@example.org")
    world.anonymous().post("/api/link/review", {"token": world.link()})
    with world.db() as db:
        assert not db.scalars(select(MailMessage)).all()
        assert len(db.scalars(select(Notification)).all()) == 1


def test_interrupted_delivery_is_resumed(world, server):
    world.user("admin.test", "sys_admin").put("/api/sys/mail", form(server))
    with world.db() as db:
        outbox.queue_mail(db, "review_decided", "a@example.org", {"name": "A", "entscheidung": "gesperrt"})
        db.commit()
        message = db.scalars(select(MailMessage)).one()
        message.status, message.lease_until = "sending", now() - dt.timedelta(minutes=1)
        db.commit()
    assert dispatch(world)["sent"] == 1


def test_templates(world):
    admin = world.user("admin.test", "sys_admin")
    assert {t["key"] for t in admin.get("/api/sys/mail/templates")} == set(templates.TEMPLATES)
    path = "/api/sys/mail/templates/review_requested"
    admin.put(path, {"subject": "Neu", "body": "Ohne Link"}, 400)
    admin.put(path, {"subject": "Neu", "body": "{{link}} {{geheim}}"}, 400)
    admin.put(path, {"subject": "Zeile\nBcc: x", "body": "{{link}}"}, 400)
    admin.put("/api/sys/mail/templates/unbekannt", {"subject": "a", "body": "b"}, 404)
    text = {"subject": "Bitte prüfen, {{name}}", "body": "Hier: {{link}}"}
    assert admin.post(path + "/preview", text)["subject"] == "Bitte prüfen, Erika Musterfrau"
    assert admin.put(path, text)["custom"] is True
    assert admin.delete(path)["custom"] is False


def test_placeholder_values_are_neutralised():
    result = templates.fill(
        "Für {{name}}",
        "Hallo {{name}} {{link}}",
        {"name": "A\r\nBcc: https://evil.example {{link}}", "link": "https://p/"},
    )
    assert "\n" not in result.subject and "https://evil" not in result.body
    assert result.body.count("https://p/") == 1


CHANGELOG = """# Changelog

## [0.3.0] – 2026-12-28

### Hinzugefügt
- **Neu:** Regeln, siehe [Handbuch](https://example.org).

### Technik
- Interna

## [0.2.0] – 2026-12-01

### Hinzugefügt
- Älter
"""


def test_update_notice_once_per_version(world, server):
    admin = world.user("admin.test", "sys_admin", email="admin@example.org")
    world.user("person.test", email="person@example.org")
    world.user("ohne.test")
    url = world.settings.public_url
    with world.db() as db:
        assert release_notes.notify(db, "0.3.0", url, CHANGELOG) == {"skipped": "smtp"}
    admin.put("/api/sys/mail", form(server))
    with world.db() as db:
        assert release_notes.notify(db, "0.3.0", url, CHANGELOG)["queued"] == 2
        db.commit()
        assert release_notes.notify(db, "0.3.0", url, CHANGELOG) == {"skipped": "already"}
        body = db.scalars(select(MailMessage)).first().body
        assert "Neu: Regeln, siehe Handbuch." in body and "Interna" not in body and "Älter" not in body
        assert db.scalars(select(User)).first()
    assert release_notes.release_date("0.3.0", CHANGELOG) == "2026-12-28"
