"""RFC 6238 TOTP; adapted from VAMIREO.recruiting authn/mfa.py."""

import hashlib
import hmac
import io
import secrets
import time

import pyotp
import segno
from cryptography.fernet import Fernet


def make_secret() -> str:
    return pyotp.random_base32()


def encrypt(secret: str, key: bytes) -> bytes:
    return Fernet(key).encrypt(b"mfa-v1:" + secret.encode())


def decrypt(blob: bytes, key: bytes) -> str:
    raw = Fernet(key).decrypt(blob)
    if not raw.startswith(b"mfa-v1:"):
        raise ValueError("Invalid MFA ciphertext context")
    return raw[7:].decode()


def provisioning_png(username: str, secret: str) -> bytes:
    uri = pyotp.TOTP(secret).provisioning_uri(name=username, issuer_name="VAMIREO.linkprotect")
    stream = io.BytesIO()
    segno.make(uri, error="m").save(stream, kind="png", scale=6, dark="#000", light="#fff")
    return stream.getvalue()


def verify_code(secret: str, code: str, user) -> bool:
    code = code.replace(" ", "")
    if len(code) != 6 or not code.isascii() or not code.isdigit():
        return False
    totp = pyotp.TOTP(secret)
    step_now = int(time.time()) // totp.interval
    for offset in (0, -1, 1):
        step = step_now + offset
        if secrets.compare_digest(totp.at(step * totp.interval), code):
            if user.mfa_step is not None and step <= user.mfa_step:
                return False
            user.mfa_step = step
            return True
    return False


def recovery_hash(key: bytes, code: str) -> str:
    return hmac.new(key, b"recovery-v1:" + code.strip().lower().encode(), hashlib.sha256).hexdigest()


def recovery_codes(key: bytes) -> tuple[list[str], list[str]]:
    codes = [secrets.token_hex(8) + "-" + secrets.token_hex(8) for _ in range(10)]
    return codes, [recovery_hash(key, c) for c in codes]


def consume_recovery(user, key: bytes, code: str) -> bool:
    candidate = recovery_hash(key, code)
    hashes = list(user.recovery_hashes or [])
    for i, stored in enumerate(hashes):
        if hmac.compare_digest(stored, candidate):
            user.recovery_hashes = hashes[:i] + hashes[i + 1 :]
            return True
    return False
