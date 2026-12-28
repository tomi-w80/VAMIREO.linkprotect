"""Pure local URL validation and opaque bearer-token handling. No URL fetches."""

import hashlib
import hmac
import re
import secrets
from urllib.parse import urlsplit, urlunsplit

HOST = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")
TOKEN = re.compile(r"([0-9a-f]{48})\.([0-9a-f]{64})")
FORBIDDEN_SUFFIXES = {"localhost", "local", "internal", "lan", "home", "onion", "invalid", "test"}


def normalize_host(host: str) -> str:
    host = host.lower()
    labels = host.split(".")
    if len(host) > 253 or len(labels) < 2 or not all(HOST.fullmatch(x) for x in labels):
        raise ValueError("Ungültige Domain")
    if not re.fullmatch(r"[a-z][a-z0-9-]{1,62}", labels[-1]) or labels[-1] in FORBIDDEN_SUFFIXES:
        raise ValueError("Nicht unterstützte Domain")
    return host


def normalize_url(value: str) -> tuple[str, str]:
    if not 1 <= len(value) <= 2048 or any(ord(c) < 33 or ord(c) > 126 or c in '\\<>"`' for c in value):
        raise ValueError("Ungültige URL")
    if re.search(r"%0[ad]", value, re.I):
        raise ValueError("Ungültige URL")
    u = urlsplit(value)
    if u.scheme not in ("http", "https") or not u.hostname or u.username is not None or u.password is not None:
        raise ValueError("Nur HTTP(S)-URLs ohne Zugangsdaten")
    host = normalize_host(u.hostname)
    port = 443 if u.scheme == "https" else 80
    if u.netloc.lower() not in (host, f"{host}:{port}"):
        raise ValueError("Ungültiger Host oder Port")
    return urlunsplit((u.scheme, host, u.path or "/", u.query, u.fragment)), host


def create_id() -> str:
    return secrets.token_hex(24)


def token_for(link_id: str, key: bytes) -> str:
    if not re.fullmatch(r"[0-9a-f]{48}", link_id):
        raise ValueError("Ungültige Kennung")
    sig = hmac.new(key, b"vamireo-link-v1:" + link_id.encode(), hashlib.sha256).hexdigest()
    return f"{link_id}.{sig}"


def verify_token(token: str, key: bytes) -> str | None:
    match = TOKEN.fullmatch(token)
    if not match:
        return None
    link_id = match.group(1)
    return link_id if hmac.compare_digest(token_for(link_id, key), token) else None


def decision(host: str, scheme: str, state: str, rule: str | None) -> str:
    if state == "denied" or rule == "deny":
        return "blocked"
    # HTTP never released: no encrypted target transport.
    if scheme != "https":
        return "blocked"
    if state == "approved" or rule == "allow":
        return "approved"
    return "requested" if state == "requested" else "review"
