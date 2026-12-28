"""Operational settings maintained in Sys. Secrets never live here."""

import re
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.models import Setting

KEY = "system"


class AppLink(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    url: str = Field(max_length=300)

    @field_validator("url")
    @classmethod
    def https_only(cls, value: str) -> str:
        value = value.strip()
        if value and not re.fullmatch(r"https://[A-Za-z0-9.-]+(?::\d{1,5})?(?:/[^\s<>\"]*)?", value):
            if not re.fullmatch(r"http://localhost(?::\d{1,5})?(?:/[^\s<>\"]*)?", value):
                raise ValueError("Adresse muss mit https:// beginnen")
        return value


class SystemSettings(BaseModel):
    session_idle_minutes: int = Field(default=30, ge=5, le=240)
    session_absolute_hours: int = Field(default=10, ge=1, le=24)
    link_ttl_days: int = Field(default=7, ge=1, le=365)
    approval_default_days: int = Field(default=7, ge=1, le=365)
    approval_max_days: int = Field(default=30, ge=1, le=365)
    notification_retention_days: int = Field(default=90, ge=1, le=730)
    mail_log_retention_days: int = Field(default=90, ge=7, le=730)
    audit_retention_months: int = Field(default=24, ge=3, le=120)
    release_mail_enabled: bool = True
    # Mails about new review requests: to every reviewer, to one shared address (e.g. a ticket system), or both.
    review_mail_to: Literal["reviewers", "shared", "both"] = "reviewers"
    review_mail_address: str = Field(default="", max_length=254)
    helpdesk: str = Field(default="", max_length=200)
    vamireo_apps: list[AppLink] = Field(default_factory=list, max_length=20)


def load(db) -> SystemSettings:
    row = db.get(Setting, KEY)
    return SystemSettings.model_validate(row.value) if row else SystemSettings()


def revision(db) -> int:
    row = db.get(Setting, KEY)
    return row.revision if row else 0


def save(db, values: SystemSettings) -> None:
    row = db.get(Setting, KEY, with_for_update=True)
    if row:
        row.value = values.model_dump()
        row.revision += 1
    else:
        db.add(Setting(key=KEY, value=values.model_dump(), revision=1))
