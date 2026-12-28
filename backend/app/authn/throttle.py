"""Fixed-window authentication throttling. Keyed digests instead of user names/IP logs."""

import hashlib
import hmac
from datetime import timedelta

from fastapi import HTTPException
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from app.models import Attempt, now

from .sessions import aware


def attempt(db, key: bytes, scope: str, name: str, limit: int):
    k = hmac.new(key, (scope + ":" + name).encode(), hashlib.sha256).hexdigest()
    current = now()
    dialect = db.get_bind().dialect.name
    insert = pg_insert if dialect == "postgresql" else sqlite_insert
    db.execute(
        insert(Attempt).values(key=k, window_start=current, count=0).on_conflict_do_nothing(index_elements=["key"])
    )
    row = db.get(Attempt, k, with_for_update=True, populate_existing=True)
    if aware(row.window_start) <= current - timedelta(minutes=10):
        row.window_start = current
        row.count = 0
    if row.count >= limit:
        db.commit()
        raise HTTPException(429, "Zu viele Versuche. Bitte in einigen Minuten erneut versuchen.")
    row.count += 1
    db.commit()
