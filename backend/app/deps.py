"""Request guards shared by all routers. Every endpoint declares its right via `Deps.guard`."""

from collections.abc import Iterator
from dataclasses import dataclass, field

from fastapi import HTTPException, Request
from sqlalchemy.orm import Session

from app import authz
from app.authn import sessions, throttle
from app.models import User, UserSession

SIGNED_IN = "signed-in"


@dataclass
class Ctx:
    db: Session
    user: User
    sess: UserSession
    token: str
    permissions: frozenset[str] = field(default_factory=frozenset)


class Deps:
    def __init__(self, settings, factory, version: str):
        self.settings = settings
        self.factory = factory
        self.version = version

    def origin(self, request: Request) -> None:
        if request.headers.get("Origin") != self.settings.public_url:
            raise HTTPException(403, "Ungültige Herkunft der Anfrage.")

    def client(self, request: Request) -> str:
        # X-Real-IP is set (never passed through) by the bundled nginx on the internal network.
        if self.settings.trust_real_ip and request.headers.get("X-Real-IP"):
            return request.headers["X-Real-IP"][:64]
        return request.client.host if request.client else "unknown"

    def rate(self, db, request: Request, account: str, scope: str) -> None:
        key = self.settings.signing_key
        throttle.attempt(db, key, scope + "-source", self.client(request), 60)
        throttle.attempt(db, key, scope + "-account", account.lower(), 8)

    def guard(self, permission: str):
        """Dependency: active session with `permission`; origin and CSRF are checked for every change."""
        if permission != SIGNED_IN and permission not in authz.PERMISSIONS:
            raise ValueError(permission)

        def dependency(request: Request) -> Iterator[Ctx]:
            mutation = request.method not in ("GET", "HEAD")
            if mutation:
                self.origin(request)
            with self.factory() as db:
                token, user, sess = sessions.load(
                    db,
                    request,
                    self.settings.signing_key,
                    mutation=mutation,
                    lock=mutation,
                    encryption_key=self.settings.encryption_key,
                    # Background polling must not keep an unattended session alive.
                    touch=request.headers.get("X-VAMIREO-Background") != "1",
                )
                granted = authz.permissions(db, user)
                if permission != SIGNED_IN and permission not in granted:
                    raise HTTPException(403, "Keine Berechtigung.")
                if not mutation:
                    db.commit()
                yield Ctx(db, user, sess, token, granted)

        dependency.__authz__ = permission  # type: ignore[attr-defined]
        return dependency


def body_reader(limit: int, message: str):
    """Streams a raw upload with a hard limit, independent of Content-Length."""

    async def read(request: Request) -> bytes:
        data = bytearray()
        async for part in request.stream():
            if len(data) + len(part) > limit:
                raise HTTPException(413, message)
            data.extend(part)
        return bytes(data)

    return read
