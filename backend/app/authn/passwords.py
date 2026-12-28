"""Passwortspeicherung lokaler Konten (Argon2id) und Passwortrichtlinie."""

import re

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

_hasher = PasswordHasher()  # Argon2id mit den Standardparametern von argon2-cffi (RFC 9106, Profil 2)
# Konstanter Hash für nicht existierende Konten, damit die Antwortzeit keine Rückschlüsse erlaubt.
_DUMMY_HASH = _hasher.hash("vamireo-linkprotect-dummy-password")

MIN_LENGTH = 12
MIN_EXTRA = 8  # Zeichen neben dem Namen der Organisation oder Anwendung
_COMMON = {
    "passwort1234",
    "password1234",
    "123456789012",
    "qwertzuiop12",
    "willkommen123",
    "sommer2026!!",
    "vamireo12345",
    "administrator",
    "hallo1234567",
}


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password_hash: str | None, password: str) -> bool:
    try:
        return _hasher.verify(password_hash or _DUMMY_HASH, password) and password_hash is not None
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def needs_rehash(password_hash: str) -> bool:
    return _hasher.check_needs_rehash(password_hash)


def _guessable(password: str, names: tuple[str, ...]) -> bool:
    """Ein Name der Organisation oder Anwendung mit wenig Zusatz, z. B. Firmenname und Jahreszahl."""
    words = {word for name in ("vamireo linkprotect", *names) for word in re.findall(r"[^\W_]{4,}", name.lower())}
    rest = password.lower()
    for word in sorted(words, key=len, reverse=True):
        rest = rest.replace(word, "")
    return len(rest) < min(len(password), MIN_EXTRA)


def policy_violations(password: str, username: str, names: tuple[str, ...] = ()) -> list[str]:
    """names: öffentlich bekannte Bezeichnungen dieser Installation (Organisation, Webadresse)."""
    problems: list[str] = []
    if len(password) < MIN_LENGTH:
        problems.append(f"Das Passwort muss mindestens {MIN_LENGTH} Zeichen lang sein.")
    if len(password) > 256:
        problems.append("Das Passwort darf höchstens 256 Zeichen lang sein.")
    if password.lower() in _COMMON:
        problems.append("Dieses Passwort ist zu verbreitet.")
    if _guessable(password, names):
        problems.append(
            f"Das Passwort besteht fast nur aus dem Namen der Organisation oder der Anwendung. "
            f"Ergänzen Sie mindestens {MIN_EXTRA} weitere Zeichen."
        )
    if username and username.lower() in password.lower():
        problems.append("Das Passwort darf den Benutzernamen nicht enthalten.")
    if len(set(password)) < 5:
        problems.append("Das Passwort enthält zu wenige unterschiedliche Zeichen.")
    return problems
