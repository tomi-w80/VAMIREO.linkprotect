import hmac
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import text

from . import service
from .config import Settings


class Registration(BaseModel):
    url: str = Field(min_length=1, max_length=2048)


class TokenInput(BaseModel):
    token: str = Field(min_length=113, max_length=113)


def create_app(settings: Settings):
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    db_factory = service.sessions(settings)
    version_path = Path(__file__).resolve().parents[2] / "VERSION"
    version = version_path.read_text().strip() if version_path.is_file() else "unbekannt"

    @app.middleware("http")
    async def safe_headers(request: Request, call_next):
        try:
            response = await call_next(request)
        except Exception:
            response = JSONResponse({"detail": "Dienst vorübergehend nicht verfügbar."}, status_code=503)
        response.headers["Cache-Control"] = "no-store"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    @app.exception_handler(RequestValidationError)
    async def invalid_input(request, exc):
        return JSONResponse({"detail": "Ungültige Eingabe."}, status_code=422)

    @app.exception_handler(Exception)
    async def unexpected(request, exc):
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

    @app.post("/api/link/status")
    def link_status(body: TokenInput):
        with db_factory() as db:
            link = load(db, body.token)
            return {"domain": link.host.replace(".", "[.]"), "status": service.status(db, link)}

    @app.post("/api/link/review")
    def request_review(body: TokenInput):
        with db_factory() as db:
            link = load(db, body.token, lock=True)
            return {"domain": link.host.replace(".", "[.]"), "status": service.review(db, link)}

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

    from .sys_api import router

    app.include_router(router(settings, db_factory, version))
    return app


def app_factory():
    return create_app(Settings.from_env())
