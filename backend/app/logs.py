"""Structured JSON logs: route template, status and duration. No addresses, names, tokens or messages."""

import json
import logging
import secrets
import sys
import time
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime

access = logging.getLogger("linkprotect.request")


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
        } | getattr(record, "fields", {})
        if record.exc_info and record.exc_info[0]:
            # The exception text may carry parameters or addresses; type and location are enough.
            payload["error"] = record.exc_info[0].__name__
            trace = record.exc_info[2]
            while trace and trace.tb_next:
                trace = trace.tb_next
            if trace:
                payload["at"] = f"{trace.tb_frame.f_code.co_name}:{trace.tb_lineno}"
        return json.dumps(payload, ensure_ascii=False)


def configure_logging() -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers[:] = [handler]
    root.setLevel(logging.INFO)
    for name in ("uvicorn", "uvicorn.error", "uvicorn.access", "celery"):
        logger = logging.getLogger(name)
        logger.handlers.clear()
        logger.propagate = True
    for name in ("uvicorn.access", "ldap3", "sqlalchemy.engine", "celery.app.trace", "celery.worker.strategy"):
        logging.getLogger(name).setLevel(logging.WARNING)


@dataclass
class Entry:
    id: str
    status: int = 0
    error: str = ""


@contextmanager
def request_log(request):
    entry = Entry(secrets.token_hex(8))
    started = time.perf_counter()
    try:
        yield entry
    finally:
        route = request.scope.get("route")
        path = getattr(route, "path", "unbekannt")
        if path != "/api/health" or entry.status >= 400:
            error = entry.error or getattr(request.state, "error", "")
            fields = {
                "request_id": entry.id,
                "method": request.method,
                "route": path,
                "status": entry.status,
                "ms": round((time.perf_counter() - started) * 1000),
            } | ({"error": error} if error else {})
            access.log(logging.ERROR if error else logging.INFO, "request", extra={"fields": fields})
