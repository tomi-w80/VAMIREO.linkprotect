import os
from dataclasses import dataclass
from urllib.parse import urlsplit

from cryptography.fernet import Fernet


@dataclass(frozen=True)
class Settings:
    database_url: str
    public_url: str
    gateway_key: str
    signing_key: bytes
    encryption_key: bytes
    ttl_hours: int = 168

    @classmethod
    def from_env(cls):
        public = os.environ["PUBLIC_URL"].rstrip("/")
        u = urlsplit(public)
        if u.scheme != "https" or not u.hostname or u.path or u.query or u.fragment or u.username or u.password:
            raise ValueError("PUBLIC_URL muss eine HTTPS-Ursprungsadresse sein")
        gateway = os.environ["GATEWAY_KEY"]
        signing = bytes.fromhex(os.environ["TOKEN_SIGNING_KEY"])
        encryption = os.environ["URL_ENCRYPTION_KEY"].encode()
        Fernet(encryption)
        if len(gateway) < 64 or len(signing) < 32 or gateway == signing.hex():
            raise ValueError("Unabhängige starke Schlüssel erforderlich")
        ttl = int(os.getenv("LINK_TTL_HOURS", "168"))
        if not 1 <= ttl <= 720:
            raise ValueError("LINK_TTL_HOURS: 1 bis 720")
        return cls(os.environ["DATABASE_URL"], public, gateway, signing, encryption, ttl)
