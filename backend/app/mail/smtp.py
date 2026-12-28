"""SMTP delivery, adapted from VAMIREO.recruiting.

Encrypted connections always check certificate and host name. The only unencrypted option is an internal
relay that an administrator confirmed (deviation A-04), and then without login: no credentials in clear text.
"""

import re
import smtplib
import ssl
from dataclasses import dataclass
from email.message import EmailMessage
from email.utils import formataddr, formatdate
from typing import Literal

from cryptography import x509
from cryptography.fernet import Fernet, InvalidToken
from pydantic import BaseModel, Field

from app.authn.accounts import clean_email
from app.models import SmtpConfig

_PREFIX = b"smtp-v1:"
TIMEOUT = 15
FIELDS = (
    "enabled",
    "host",
    "port",
    "security",
    "username",
    "from_address",
    "from_name",
    "reply_to",
    "ca_certificates_pem",
    "max_attempts",
)


class SmtpError(Exception):
    """Delivery failed; the message never contains credentials."""


class SmtpForm(BaseModel):
    enabled: bool = False
    host: str = Field(default="", max_length=253)
    port: int = Field(default=587, ge=1, le=65535)
    security: Literal["starttls", "tls", "none"] = "starttls"
    confirm_unencrypted: bool = False
    username: str = Field(default="", max_length=254)
    password: str | None = Field(default=None, max_length=1024)
    from_address: str = Field(default="", max_length=254)
    from_name: str = Field(default="", max_length=120)
    reply_to: str = Field(default="", max_length=254)
    ca_certificates_pem: str = Field(default="", max_length=65536)
    max_attempts: int = Field(default=6, ge=1, le=10)
    revision: int = Field(default=1, ge=1)


@dataclass(frozen=True)
class OutgoingMail:
    to: str
    subject: str
    body: str
    message_id: str


def get_config(db, lock=False) -> SmtpConfig:
    return db.get(SmtpConfig, 1, with_for_update=lock, populate_existing=True) or SmtpConfig(
        id=1,
        enabled=False,
        host="",
        port=587,
        security="starttls",
        username="",
        from_address="",
        from_name="",
        reply_to="",
        ca_certificates_pem="",
        max_attempts=6,
        revision=1,
    )


def public(cfg: SmtpConfig) -> dict:
    return {k: getattr(cfg, k) for k in FIELDS} | {
        "revision": cfg.revision,
        "has_password": bool(cfg.password_enc),
    }


def candidate(form: SmtpForm, old: SmtpConfig, key: bytes, require_complete=False) -> SmtpConfig:
    values = form.model_dump(exclude={"password", "revision", "confirm_unencrypted"})
    for k in ("host", "username", "from_address", "from_name", "reply_to", "ca_certificates_pem"):
        values[k] = values[k].strip()
    values["host"] = values["host"].lower()
    if values["host"] and not re.fullmatch(r"[a-z0-9](?:[a-z0-9.-]{0,251}[a-z0-9])?", values["host"]):
        raise ValueError("Gültigen DNS-Namen des Mailservers eingeben.")
    for k, label in (("from_address", "Absenderadresse"), ("reply_to", "Antwortadresse")):
        if values[k] and clean_email(values[k]) != values[k]:
            raise ValueError(f"{label} ist keine gültige E-Mail-Adresse.")
    if any(ord(c) < 32 for c in values["from_name"] + values["username"]):
        raise ValueError("Steuerzeichen sind nicht zulässig.")
    if values["ca_certificates_pem"]:
        try:
            if not x509.load_pem_x509_certificates(values["ca_certificates_pem"].encode()):
                raise ValueError()
        except ValueError:
            raise ValueError("CA-Zertifikate müssen im PEM-Format vorliegen.") from None
    encrypted = old.password_enc
    if form.password is not None:
        encrypted = Fernet(key).encrypt(_PREFIX + form.password.encode()) if form.password else None
    if values["security"] == "none":
        if not form.confirm_unencrypted:
            raise ValueError("Bitte bestätigen, dass der Mailserver nur im internen Netz erreichbar ist.")
        if values["username"] or form.password:
            raise ValueError("Ohne Verschlüsselung ist keine Anmeldung am Mailserver zulässig.")
        encrypted = None
    if values["enabled"] or require_complete:
        if not values["host"] or not values["from_address"]:
            raise ValueError("Server und Absenderadresse sind erforderlich.")
        if values["username"] and not encrypted:
            raise ValueError("Zum Benutzernamen fehlt das Passwort.")
    return SmtpConfig(id=1, revision=old.revision, password_enc=encrypted, **values)


def _password(cfg: SmtpConfig, key: bytes) -> str | None:
    if not cfg.password_enc:
        return None
    try:
        raw = Fernet(key).decrypt(cfg.password_enc)
    except InvalidToken:
        raise SmtpError("Gespeichertes Passwort ist nicht lesbar. Bitte neu eingeben.") from None
    if not raw.startswith(_PREFIX):
        raise SmtpError("Gespeichertes Passwort ist nicht lesbar. Bitte neu eingeben.")
    return raw[len(_PREFIX) :].decode()


def _tls(cfg: SmtpConfig) -> ssl.SSLContext:
    ctx = ssl.create_default_context()
    if cfg.ca_certificates_pem.strip():
        ctx.load_verify_locations(cadata=cfg.ca_certificates_pem)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    return ctx


def explain(exc: BaseException) -> str:
    """Understandable cause. Server texts are left out because they may echo addresses or credentials."""
    if isinstance(exc, ssl.SSLCertVerificationError):
        return "TLS-Zertifikat oder Hostname des Mailservers konnte nicht geprüft werden."
    if isinstance(exc, smtplib.SMTPAuthenticationError):
        return "Anmeldung am Mailserver fehlgeschlagen. Benutzername oder Passwort prüfen."
    if isinstance(exc, smtplib.SMTPRecipientsRefused):
        return "Der Mailserver hat die Empfängeradresse abgelehnt."
    if isinstance(exc, smtplib.SMTPSenderRefused):
        return "Der Mailserver hat die Absenderadresse abgelehnt."
    if isinstance(exc, smtplib.SMTPResponseException):
        return f"Der Mailserver hat die Nachricht abgelehnt (SMTP {exc.smtp_code})."
    if isinstance(exc, ssl.SSLError):
        return "Verschlüsselte Verbindung zum Mailserver nicht möglich. Port und Verschlüsselung prüfen."
    return "Mailserver nicht erreichbar oder Verbindung abgebrochen."


def _mime(cfg: SmtpConfig, mail: OutgoingMail) -> EmailMessage:
    msg = EmailMessage()
    msg["From"] = formataddr((cfg.from_name, cfg.from_address)) if cfg.from_name else cfg.from_address
    msg["To"] = mail.to
    if cfg.reply_to:
        msg["Reply-To"] = cfg.reply_to
    msg["Subject"] = mail.subject
    msg["Date"] = formatdate(localtime=False)
    msg["Message-ID"] = mail.message_id
    msg["Auto-Submitted"] = "auto-generated"
    msg.set_content(mail.body, charset="utf-8")
    return msg


def send(cfg: SmtpConfig, key: bytes, mail: OutgoingMail) -> None:
    secret = _password(cfg, key)
    try:
        client: smtplib.SMTP
        if cfg.security == "tls":
            client = smtplib.SMTP_SSL(cfg.host, cfg.port, timeout=TIMEOUT, context=_tls(cfg))
        else:
            client = smtplib.SMTP(cfg.host, cfg.port, timeout=TIMEOUT)
        with client:
            client.ehlo()
            if cfg.security == "starttls":
                if not client.has_extn("starttls"):
                    raise SmtpError("Der Mailserver bietet kein STARTTLS an. Port und Verschlüsselung prüfen.")
                client.starttls(context=_tls(cfg))
                client.ehlo()
            if cfg.username and secret is not None:
                if cfg.security == "none":
                    raise SmtpError("Ohne Verschlüsselung ist keine Anmeldung am Mailserver zulässig.")
                client.login(cfg.username, secret)
            client.send_message(_mime(cfg, mail))
    except SmtpError:
        raise
    except (smtplib.SMTPException, OSError, ValueError) as exc:
        raise SmtpError(explain(exc)) from None
