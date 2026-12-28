import hmac
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import text

from . import admin_api, authz, me_api, service, sys_api, work_api
from .authn import sessions
from .config import Settings
from .deps import Deps
from .logs import configure_logging, request_log
from .models import User


class Registration(BaseModel):
    url: str = Field(min_length=1, max_length=2048)


class TokenInput(BaseModel):
    token: str = Field(min_length=113, max_length=113)


def create_app(settings: Settings):
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    db_factory = service.sessions(settings)
    version_path = Path(__file__).resolve().parents[2] / "VERSION"
    version = version_path.read_text().strip() if version_path.is_file() else "unbekannt"

    deps = Deps(settings, db_factory, version)

    @app.middleware("http")
    async def safe_headers(request: Request, call_next):
        with request_log(request) as entry:
            try:
                response = await call_next(request)
            except Exception as exc:
                entry.error = type(exc).__name__
                response = JSONResponse({"detail": "Dienst vorübergehend nicht verfügbar."}, status_code=503)
            entry.status = response.status_code
            response.headers["X-Request-ID"] = entry.id
        response.headers["Cache-Control"] = "no-store"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    @app.exception_handler(RequestValidationError)
    async def invalid_input(request, exc):
        return JSONResponse({"detail": "Ungültige Eingabe."}, status_code=422)

    @app.exception_handler(Exception)
    async def unexpected(request, exc):
        request.state.error = type(exc).__name__
        # Never echo URLs, tokens or database parameters to response.
        return JSONResponse({"detail": "Dienst vorübergehend nicht verfügbar."}, status_code=503)

    @app.get("/api/health")
    def health():
        with db_factory() as db:
            db.execute(text("SELECT 1"))
        return {"status": "ok", "version": version}

    @app.post("/api/gateway/register", status_code=201)
    def register(body: Registration, authorization: str = Header(default="")):
        if not hmac.compare_digest(authorization.encode(), ("Bearer " + settings.gateway_key).encode()):
            raise HTTPException(401, "Gateway nicht autorisiert.")
        try:
            with db_factory() as db:
                return {"portal_url": service.register(db, settings, body.url)}
        except ValueError:
            raise HTTPException(400, "URL wird nicht unterstützt.") from None

    def load(db, token, lock=False):
        link = service.resolve(db, settings, token, lock=lock)
        if link is None:
            raise HTTPException(404, "Link ungültig oder abgelaufen.")
        return link

    def signed_in(request: Request) -> str | None:
        """Optional requester: only an active session of the same origin, never a Sys account."""
        if not request.cookies.get(sessions.COOKIE) or request.headers.get("Origin") != settings.public_url:
            return None
        with db_factory() as db:
            try:
                _, user, _ = sessions.load(db, request, settings.signing_key, encryption_key=settings.encryption_key)
            except HTTPException:
                return None
            result = None if authz.is_sys(db, user) else user.id
            db.commit()
            return result

    @app.post("/api/link/status")
    def link_status(body: TokenInput):
        with db_factory() as db:
            link = load(db, body.token)
            return {"domain": service.defang(link.host), "status": service.status(db, link)}

    @app.post("/api/link/review")
    def request_review(body: TokenInput, request: Request):
        user_id = signed_in(request)
        with db_factory() as db:
            link = load(db, body.token, lock=True)
            user = db.get(User, user_id) if user_id else None
            result = service.review(db, settings, link, user)
            # `notify` tells the portal whether the person will hear about the decision.
            return {"domain": service.defang(link.host), "status": result, "notify": user is not None}

    @app.post("/api/link/release")
    def release(body: TokenInput):
        with db_factory() as db:
            link = load(db, body.token, lock=True)
            try:
                url = service.release(db, settings, link)
            except ValueError:
                url = None
            if url is None:
                raise HTTPException(403, "Link nicht freigegeben.")
            return {"url": url}

    for module in (sys_api, admin_api, work_api, me_api):
        app.include_router(module.router(deps))
    return app


def app_factory():
    configure_logging()
    return create_app(Settings.from_env())
