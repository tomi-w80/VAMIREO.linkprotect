"""Mail templates with `{{placeholder}}`. Defaults ship with the application, Sys may override them."""

import re
from dataclasses import dataclass

from app.models import MailTemplate

_PATTERN = re.compile(r"\{\{\s*([^{}]*?)\s*\}\}")
FOOTER = "\n\nDiese Nachricht wurde automatisch von {{anwendung}} versendet.\n{{organisation}}"


@dataclass(frozen=True)
class Template:
    label: str
    subject: str
    body: str
    placeholders: dict[str, str]
    required: tuple[str, ...] = ()


@dataclass(frozen=True)
class Rendered:
    subject: str
    body: str


_COMMON = {
    "name": "Anzeigename der empfangenden Person",
    "anwendung": "Name der Anwendung",
    "organisation": "Name der Organisation",
    "link": "Link in die Anwendung",
}
# Deliberately no domain or target address: mail bodies stay free of link data.
TEMPLATES: dict[str, Template] = {
    "review_requested": Template(
        "Neue Freigabeanfrage",
        "{{anwendung}}: Neue Freigabeanfrage",
        "Hallo {{name}},\n\nfür einen gesperrten Link wurde eine Freigabe angefragt.\n\n"
        "Anfrage prüfen: {{link}}" + FOOTER,
        _COMMON,
        ("link",),
    ),
    "review_decided": Template(
        "Entscheidung über eine Freigabeanfrage",
        "{{anwendung}}: Ihre Anfrage wurde {{entscheidung}}",
        "Hallo {{name}},\n\nüber Ihre Freigabeanfrage wurde entschieden. Ergebnis: {{entscheidung}}.\n\n"
        "Eigene Anfragen ansehen: {{link}}\n\n"
        "Eine Freigabe ist keine Garantie für sichere Inhalte. Bitte bleiben Sie aufmerksam." + FOOTER,
        _COMMON | {"entscheidung": "„freigegeben“ oder „gesperrt“"},
        ("entscheidung",),
    ),
    "release_update": Template(
        "Update-Mitteilung",
        "{{anwendung}} {{version}}: Neuerungen",
        "Hallo {{name}},\n\n{{anwendung}} wurde auf Version {{version}} aktualisiert. Die Änderungen im Überblick:\n\n"
        "{{aenderungen}}\n\nHandbuch und Changelog: {{link}}" + FOOTER,
        _COMMON | {"version": "Neue Versionsnummer", "aenderungen": "Änderungen aus dem Changelog"},
        ("aenderungen",),
    ),
}
SAMPLES = {
    "name": "Erika Musterfrau",
    "anwendung": "VAMIREO.linkprotect",
    "organisation": "Beispielorganisation",
    "link": "https://linkprotect.example.org/app/links",
    "entscheidung": "freigegeben",
    "version": "1.2.3",
    "aenderungen": "Hinzugefügt\n-----------\n- Beispiel für eine Neuerung",
}
_MULTILINE = {"aenderungen"}


def used(text: str) -> set[str]:
    return {m.group(1) for m in _PATTERN.finditer(text)}


def validate(key: str, subject: str, body: str) -> None:
    template = TEMPLATES[key]
    names = used(subject) | used(body)
    unknown = sorted(names - template.placeholders.keys())
    if unknown:
        raise ValueError("Unbekannte Platzhalter: " + ", ".join(unknown))
    missing = sorted(set(template.required) - names)
    if missing:
        raise ValueError("Pflichtplatzhalter fehlen: " + ", ".join(missing))
    if not subject.strip() or any(ord(c) < 32 for c in subject):
        raise ValueError("Der Betreff darf nicht leer sein und keine Zeilenumbrüche enthalten.")


def _clean(name: str, value: str) -> str:
    if name in _MULTILINE:
        return "".join(c for c in value if c in "\n\t" or ord(c) >= 32)
    value = " ".join("".join(c if ord(c) >= 32 else " " for c in value).split())
    # A display name must not turn into a clickable address or another placeholder.
    return value if name == "link" else value.replace("://", "[:]//").replace("{{", "").replace("}}", "")


def fill(subject: str, body: str, values: dict[str, str]) -> Rendered:
    clean = {k: _clean(k, v) for k, v in values.items()}

    def replace(text: str) -> str:
        return _PATTERN.sub(lambda m: clean.get(m.group(1), ""), text)

    return Rendered(" ".join(replace(subject).split())[:300], replace(body).strip() + "\n")


def current(db, key: str) -> tuple[str, str, bool]:
    override = db.get(MailTemplate, key)
    if override:
        return override.subject, override.body, True
    return TEMPLATES[key].subject, TEMPLATES[key].body, False


def render(db, key: str, values: dict[str, str]) -> Rendered:
    subject, body, _ = current(db, key)
    return fill(subject, body, values)
