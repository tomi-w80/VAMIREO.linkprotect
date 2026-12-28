"""LDAP settings adapted from VAMIREO.recruiting; no credentials in API output."""

import re
from typing import Literal

from cryptography import x509
from cryptography.fernet import Fernet, InvalidToken
from ldap3.utils.dn import parse_dn
from pydantic import BaseModel, Field

from app.models import LdapConfig

from .directory import Directory, DirectoryError, DirectorySettings, DirectoryUnavailable

_PREFIX = b"ldap-bind-v1:"
# Active Directory nimmt das Dienstkonto auch als name@domäne oder DOMÄNE\\name an.
_ACCOUNT = r"[^@\\/\"\[\]:;|=,+*?<>\x00-\x1f]+"
_BIND_NAME = re.compile(rf"{_ACCOUNT}@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*|[A-Za-z0-9._-]+\\{_ACCOUNT}")


class LdapForm(BaseModel):
    enabled: bool = False
    host: str = Field(default="", max_length=253)
    security: Literal["ldaps", "starttls"] = "ldaps"
    base_dn: str = Field(default="", max_length=1024)
    bind_dn: str = Field(default="", max_length=1024)
    bind_password: str | None = Field(default=None, max_length=1024)
    access_group_dn: str = Field(default="", max_length=1024)
    ca_certificates_pem: str = Field(default="", max_length=65536)
    revision: int = Field(default=1, ge=1)


def get_config(db, lock=False):
    return db.get(LdapConfig, 1, with_for_update=lock, populate_existing=True) or LdapConfig(
        id=1,
        enabled=False,
        host="",
        security="ldaps",
        base_dn="",
        bind_dn="",
        access_group_dn="",
        ca_certificates_pem="",
        revision=1,
    )


def public(cfg):
    return {
        k: getattr(cfg, k)
        for k in (
            "enabled",
            "host",
            "security",
            "base_dn",
            "bind_dn",
            "access_group_dn",
            "ca_certificates_pem",
            "revision",
        )
    } | {"has_bind_password": bool(cfg.bind_password_enc)}


def _is_dn(value: str) -> bool:
    try:
        return bool(parse_dn(value))
    except Exception:
        return False


def candidate(form, old, key, require_complete=False):
    values = form.model_dump(exclude={"bind_password", "revision"})
    for k in ("host", "base_dn", "bind_dn", "access_group_dn", "ca_certificates_pem"):
        values[k] = values[k].strip()
    values["host"] = values["host"].lower()
    host = values["host"]
    if host and (
        len(host) > 253
        or not all(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label) for label in host.split("."))
        or "." not in host
        or all(c.isdigit() or c == "." for c in host)
    ):
        raise ValueError("Vollqualifizierten DNS-Namen des Domänencontrollers eingeben (keine IP oder URL).")
    if values["base_dn"] and not _is_dn(values["base_dn"]):
        raise ValueError("Base-DN ist kein gültiger LDAP-DN, zum Beispiel DC=example,DC=org.")
    if values["bind_dn"] and not _BIND_NAME.fullmatch(values["bind_dn"]) and not _is_dn(values["bind_dn"]):
        raise ValueError("Dienstkonto als name@domäne, DOMÄNE\\name oder vollständigen Bind-DN eingeben.")
    if values["access_group_dn"] and not _is_dn(values["access_group_dn"]):
        raise ValueError("Zugangsgruppe ist kein gültiger LDAP-DN, zum Beispiel CN=Gruppe,DC=example,DC=org.")
    if values["ca_certificates_pem"]:
        try:
            certs = x509.load_pem_x509_certificates(values["ca_certificates_pem"].encode())
            if not certs:
                raise ValueError()
        except ValueError:
            raise ValueError("CA-Zertifikate müssen im PEM-Format vorliegen.") from None
    encrypted = old.bind_password_enc
    if form.bind_password is not None:
        encrypted = Fernet(key).encrypt(_PREFIX + form.bind_password.encode()) if form.bind_password else None
    if values["enabled"] or require_complete:
        if not all(values[k] for k in ("host", "base_dn", "bind_dn", "access_group_dn")) or not encrypted:
            raise ValueError(
                "DNS-Name, Base-DN, Dienstkonto, Bind-Passwort und genau eine Zugangsgruppe sind erforderlich."
            )
    return LdapConfig(id=1, revision=old.revision, bind_password_enc=encrypted, **values)


def directory(cfg, key, require_enabled=True):
    if require_enabled and not cfg.enabled:
        raise DirectoryError("ldap_disabled")
    try:
        raw = Fernet(key).decrypt(cfg.bind_password_enc) if cfg.bind_password_enc else b""
        if not raw.startswith(_PREFIX):
            raise DirectoryUnavailable("service_bind_missing")
        password = raw[len(_PREFIX) :].decode()
    except (InvalidToken, UnicodeError):
        raise DirectoryUnavailable("service_bind_missing") from None
    if not password or not cfg.host:
        raise DirectoryUnavailable("service_bind_missing")
    return Directory(
        DirectorySettings(
            hosts=(cfg.host,),
            port=636 if cfg.security == "ldaps" else 389,
            security=cfg.security,
            base_dn=cfg.base_dn,
            bind_dn=cfg.bind_dn,
            bind_password=password,
            user_filter="(&(objectCategory=person)(objectClass=user))",
            access_group_dn=cfg.access_group_dn,
            nested_groups=True,
            mode="active_directory",
            active_filter=None,
            attr_username="sAMAccountName",
            attr_directory_id="objectGUID",
            attr_first_name="givenName",
            attr_last_name="sn",
            attr_email="mail",
            ca_certificates_pem=cfg.ca_certificates_pem,
            timeout=5,
        )
    )


ERRORS = {
    "certificate_error": "TLS-Zertifikat oder Hostname konnte nicht geprüft werden.",
    "starttls_failed": "STARTTLS fehlgeschlagen.",
    "directory_unavailable": "Verzeichnisdienst nicht erreichbar oder Anfrage fehlgeschlagen.",
    "service_bind_missing": "Dienstkonto oder Bind-Passwort fehlt.",
    "service_bind_failed": "Anmeldung des Dienstkontos fehlgeschlagen.",
    "base_dn_invalid": "Base-DN fehlt oder ist nicht lesbar.",
    "group_not_found": "Zugangsgruppe nicht gefunden.",
    "group_missing": "Zugangsgruppe fehlt.",
    "account_status_missing": "Kontostatus nicht lesbar.",
    "ldap_disabled": "AD-Anmeldung deaktiviert.",
}


def error_message(exc):
    return ERRORS.get(getattr(exc, "code", ""), "Verzeichnisdienst nicht erreichbar oder Anfrage fehlgeschlagen.")
