"""SPNEGO with an AES-only, service-specific MIT keytab. Never expose ticket/key bytes."""

import base64
import hashlib
import os
import re
import stat
import struct
from datetime import timedelta
from pathlib import Path
from urllib.parse import urlsplit

from pydantic import BaseModel, Field
from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from app.models import KerberosConfig, KerberosReplay, now

AES = {17: ("AES128-SHA1", 16), 18: ("AES256-SHA1", 32), 19: ("AES128-SHA256", 16), 20: ("AES256-SHA384", 32)}
MAX_KEYTAB = 1024 * 1024
MAX_HEADER = 32 * 1024
KRB5 = "1.2.840.113554.1.2.2"


class KerberosForm(BaseModel):
    enabled: bool = False
    realm: str = Field(default="", max_length=253)
    auto_login: bool = False
    revision: int = Field(default=1, ge=1)


class Rejected(Exception):
    pass


def config(db, lock=False):
    return db.get(KerberosConfig, 1, with_for_update=lock, populate_existing=True) or KerberosConfig(
        id=1, enabled=False, realm="", auto_login=False, revision=1
    )


def keytab_path():
    return Path(os.getenv("LINKPROTECT_KERBEROS_KEYTAB", "/run/secrets/linkprotect-kerberos"))


def fqdn(value):
    return bool(
        value
        and "." in value
        and len(value) <= 253
        and not all(c.isdigit() or c == "." for c in value)
        and all(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label, re.I) for label in value.split("."))
    )


def principal(public_url, realm):
    host = urlsplit(public_url).hostname
    return f"HTTP/{host.lower()}@{realm}" if fqdn(host) and fqdn(realm) else ""


def parse_keytab(data):
    """MIT v0x0502. Parse bounded records, including deleted entries and optional kvno32."""
    if len(data) > MAX_KEYTAB or data[:2] != b"\x05\x02":
        raise ValueError("Unbekanntes oder zu großes Keytab-Format.")
    pos = 2
    entries = []
    try:
        while pos < len(data):
            size = struct.unpack_from(">i", data, pos)[0]
            pos += 4
            if size == 0:
                if any(data[pos:]):
                    raise ValueError()
                break
            if pos + abs(size) > len(data):
                raise ValueError()
            rec = data[pos : pos + abs(size)]
            pos += abs(size)
            if size < 0:
                continue
            p = 0

            def take(n):
                nonlocal p
                if n < 0 or p + n > len(rec):  # noqa: B023
                    raise ValueError()
                value = rec[p : p + n]  # noqa: B023
                p += n
                return value

            def u16():
                return struct.unpack(">H", take(2))[0]

            def counted():
                value = take(u16()).decode("ascii")
                if not value or not re.fullmatch(r"[A-Za-z0-9._-]+", value):
                    raise ValueError()
                return value

            n = u16()
            if not 1 <= n <= 8:
                raise ValueError()
            realm = counted()
            parts = [counted() for _ in range(n)]
            take(8)  # name type, timestamp
            kvno = take(1)[0]
            enctype = u16()
            length = u16()
            take(length)
            # MIT v2 permits trailing record space (reused holes); Heimdal may append flags.
            if len(rec) - p >= 4:
                kvno = struct.unpack(">I", take(4))[0] or kvno
            if not length or not kvno:
                raise ValueError()
            strong = enctype in AES and length == AES[enctype][1]
            entries.append(
                {
                    "principal": "/".join(parts) + "@" + realm,
                    "kvno": kvno,
                    "enctype": enctype,
                    "enctype_name": AES.get(enctype, ("RC4" if enctype == 23 else "DES/anderer Typ", 0))[0],
                    "strong": strong,
                }
            )
    except (ValueError, UnicodeError, struct.error, IndexError):
        raise ValueError("Keytab-Datei beschädigt oder nicht unterstützt.") from None
    if not entries:
        raise ValueError("Keytab enthält keine Schlüssel.")
    return entries


def inspect(cfg, public_url, ldap):
    spn = principal(public_url, cfg.realm)
    problems = []
    entries = []
    if not spn:
        problems.append("Gültiger Kerberos-Realm und DNS-Hostname in PUBLIC_URL erforderlich.")
    if not ldap.enabled:
        problems.append("AD/LDAP muss aktiviert sein.")
    else:
        from ldap3.utils.dn import parse_dn

        try:
            domain = ".".join(value for attr, value, _ in parse_dn(ldap.base_dn) if attr.lower() == "dc").upper()
        except Exception:
            domain = ""
        if not domain or cfg.realm != domain:
            problems.append("Kerberos-Realm muss zur AD-Domäne des Base-DN passen.")
    try:
        path = keytab_path()
        if not stat.S_ISREG(path.stat().st_mode):
            raise ValueError("Keytab muss eine reguläre Datei sein.")
        with path.open("rb") as f:
            entries = parse_keytab(f.read(MAX_KEYTAB + 1))
    except FileNotFoundError:
        problems.append("Docker-Secret mit Keytab fehlt.")
    except OSError:
        problems.append("Docker-Secret mit Keytab nicht lesbar.")
    except ValueError as exc:
        problems.append(str(exc))
    if entries:
        if not spn or any(e["principal"] != spn for e in entries):
            problems.append("Keytab muss ausschließlich den erwarteten HTTP-Dienstprinzipal enthalten.")
        if any(not e["strong"] for e in entries):
            problems.append("Nur AES-Schlüssel sind erlaubt. RC4, DES und andere Typen entfernen.")
    return {
        "enabled": cfg.enabled,
        "realm": cfg.realm,
        "auto_login": cfg.auto_login,
        "revision": cfg.revision,
        "service_principal": spn,
        "active": cfg.enabled and not problems,
        "entries": entries,
        "problems": problems,
    }


def decode_token(header):
    if len(header) > MAX_HEADER:
        raise Rejected()
    fields = header.split(" ", 1)
    if len(fields) != 2 or fields[0].lower() != "negotiate":
        raise Rejected()
    try:
        token = base64.b64decode(fields[1], validate=True)
    except ValueError:
        raise Rejected() from None
    if not token or b"NTLMSSP\x00" in token[:200]:
        raise Rejected()
    return token


def accept(token, spn, realm):
    import gssapi

    try:
        name = gssapi.Name(spn, gssapi.NameType.kerberos_principal)
        # SPNEGO is a negotiation wrapper around Kerberos. Let GSSAPI acquire the
        # service-specific acceptor credential, then enforce the negotiated mechanism.
        creds = gssapi.Credentials(name=name, usage="accept", store={"keytab": str(keytab_path())})
        ctx = gssapi.SecurityContext(creds=creds, usage="accept")
        out = ctx.step(token)
        if not ctx.complete:
            raise Rejected("incomplete")
        if ctx.mech is None or ctx.mech.dotted_form != KRB5:
            raise Rejected("not_kerberos")
        user, sep, user_realm = str(ctx.initiator_name).rpartition("@")
        if not sep or user_realm != realm or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,63}", user):
            raise Rejected("invalid_principal")
        return user.lower(), out
    except gssapi.exceptions.GSSError as exc:
        # Numeric GSSAPI codes only, not untrusted native text, ticket or principal.
        raise Rejected("gssapi_error", exc.maj_code, exc.min_code) from None


def register(db, token):
    """Atomic across workers; MIT replay protection remains enabled as well."""
    current = now()
    db.execute(delete(KerberosReplay).where(KerberosReplay.seen_at < current - timedelta(hours=24)))
    insert = pg_insert if db.get_bind().dialect.name == "postgresql" else sqlite_insert
    # RETURNING is reliable with both psycopg and SQLite. INSERT rowcount is not portable.
    result = db.execute(
        insert(KerberosReplay)
        .values(token_hash=hashlib.sha256(token).hexdigest(), seen_at=current)
        .on_conflict_do_nothing(index_elements=["token_hash"])
        .returning(KerberosReplay.token_hash)
    )
    accepted = result.scalar_one_or_none() is not None
    db.commit()
    return accepted
