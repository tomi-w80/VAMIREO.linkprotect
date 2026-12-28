"""One-time update mail per version, taken from CHANGELOG.md (adapted from VAMIREO.recruiting)."""

import re
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import select

from app import settings_store
from app.authn.accounts import audit
from app.models import Setting, User, now

from . import outbox, smtp

STATE_KEY = "release_notification"
_HEADING = re.compile(r"^## \[?(\d+)\.(\d+)\.(\d+)\]?(.*)$")
_DATE = re.compile(r"(\d{4}-\d{2}-\d{2})")


@dataclass(frozen=True)
class Section:
    version: tuple[int, int, int]
    title: str
    body: str


def changelog() -> str:
    path = Path(__file__).resolve().parents[3] / "CHANGELOG.md"
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def parse_version(value: str) -> tuple[int, int, int] | None:
    m = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", value.strip())
    return (int(m[1]), int(m[2]), int(m[3])) if m else None


def sections(markdown: str) -> list[Section]:
    found: list[Section] = []
    head: tuple[tuple[int, int, int], str] | None = None
    lines: list[str] = []
    for line in [*markdown.splitlines(), "## "]:
        if line.startswith("## "):
            if head:
                found.append(Section(head[0], head[1], "\n".join(lines).strip()))
            m = _HEADING.match(line)
            head = (
                ((int(m[1]), int(m[2]), int(m[3])), line[3:].replace("[", "").replace("]", "").strip()) if m else None
            )
            lines = []
        elif head:
            lines.append(line)
    return found


def release_date(version: str, markdown: str | None = None) -> str | None:
    wanted = parse_version(version)
    for section in sections(changelog() if markdown is None else markdown):
        if section.version == wanted:
            m = _DATE.search(section.title)
            return m[1] if m else None
    return None


def to_plain_text(markdown: str) -> str:
    """Readable text without the subsection „Technik“ (TA-C03)."""
    out: list[str] = []
    skip = False
    for line in markdown.splitlines():
        heading = re.match(r"^#{3,6}\s+(.*)$", line)
        if heading:
            title = heading[1].strip()
            skip = title.lower() == "technik"
            if not skip:
                out.extend([title, "-" * len(title)])
        elif not skip:
            out.append(re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", line).replace("**", "").replace("`", "").rstrip())
    return re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip()


def notify(db, version: str, public_url: str, markdown: str | None = None) -> dict:
    current = parse_version(version)
    if current is None:
        return {"skipped": "version"}
    if not settings_store.load(db).release_mail_enabled:
        return {"skipped": "disabled"}
    if not smtp.get_config(db).enabled:
        return {"skipped": "smtp"}
    state = db.get(Setting, STATE_KEY, with_for_update=True)
    last = parse_version(str(state.value.get("version", ""))) if state else None
    if last is not None and last >= current:
        return {"skipped": "already"}
    entries = [
        s
        for s in sections(changelog() if markdown is None else markdown)
        if s.version <= current and (s.version > last if last else s.version == current)
    ]
    text = "\n\n".join(f"Version {s.title}\n\n{to_plain_text(s.body)}" for s in entries)
    queued = 0
    for user in db.scalars(select(User).where(User.active.is_(True), User.email != "").order_by(User.id)):
        if outbox.queue_mail(
            db,
            "release_update",
            user.email,
            {
                "name": user.display_name,
                "version": version,
                "aenderungen": text,
                "link": public_url + "/app/sys/changelog",
            },
            "release:" + version,
            user_id=user.id,
            idempotency_key=f"release:{version}:{user.id}",
        ):
            queued += 1
    value = {"version": version, "notified_at": now().isoformat(), "recipients": queued}
    if state:
        state.value = value
    else:
        db.add(Setting(key=STATE_KEY, value=value, revision=1))
    audit(db, "release_notified", version, details={"empfaenger": queued})
    return {"version": version, "queued": queued}
