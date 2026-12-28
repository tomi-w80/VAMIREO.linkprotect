"""Background jobs (Celery with Redis): mail delivery, cleanup, update notice."""

import logging
import os
from functools import lru_cache
from pathlib import Path

from celery import Celery
from celery.signals import setup_logging, worker_ready

from app import maintenance, service
from app.config import Settings
from app.logs import configure_logging
from app.mail import outbox, release_notes

log = logging.getLogger("linkprotect.worker")

celery_app = Celery("linkprotect", broker=os.getenv("REDIS_URL", "redis://redis:6379/0"))
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_backend=None,
    task_ignore_result=True,
    timezone="Europe/Berlin",
    enable_utc=True,
    worker_hijack_root_logger=False,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    broker_connection_retry_on_startup=True,
    beat_schedule={
        # `expires` keeps missed runs from piling up while the worker is down.
        "mail-dispatch": {"task": "linkprotect.mail_dispatch", "schedule": 15.0, "options": {"expires": 15}},
        "cleanup": {"task": "linkprotect.cleanup", "schedule": 3600.0, "options": {"expires": 3600}},
        "release-notify": {"task": "linkprotect.release_notify", "schedule": 300.0, "options": {"expires": 300}},
    },
)


@setup_logging.connect
def _logging(**_: object) -> None:
    configure_logging()


@lru_cache
def _context():
    settings = Settings.from_env()
    return settings, service.sessions(settings)


def version() -> str:
    path = Path(__file__).resolve().parents[2] / "VERSION"
    return path.read_text().strip() if path.is_file() else ""


@celery_app.task(name="linkprotect.mail_dispatch")
def mail_dispatch() -> None:
    settings, factory = _context()
    with factory() as db:
        counts = outbox.dispatch_due(db, settings.encryption_key)
    if any(counts.values()):
        log.info("mail", extra={"fields": counts})


@celery_app.task(name="linkprotect.cleanup")
def cleanup() -> None:
    _, factory = _context()
    with factory() as db:
        removed = maintenance.cleanup(db)
    log.info("cleanup", extra={"fields": removed})


@celery_app.task(name="linkprotect.release_notify")
def release_notify() -> None:
    settings, factory = _context()
    with factory() as db:
        result = release_notes.notify(db, version(), settings.public_url)
        db.commit()
    if "queued" in result:
        log.info("release", extra={"fields": result})


@worker_ready.connect
def _after_update(**_: object) -> None:
    """After an update the notice is checked at once instead of after five minutes."""
    celery_app.send_task("linkprotect.release_notify")
