"""Sys pages: roles, settings, mail delivery and audit log."""

from datetime import UTC, datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app import authz, settings_store
from app.authn import accounts, sessions, throttle
from app.deps import Ctx, Deps
from app.mail import outbox, smtp, templates
from app.models import Audit, MailMessage, MailTemplate, Organization, Role, User, now
from app.security import create_id

PAGE = 50


class RoleForm(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    description: str = Field(default="", max_length=300)
    area: Literal["sys", "work"]
    permissions: list[str] = Field(max_length=100)
    revision: int = Field(default=1, ge=1)


class SettingsForm(settings_store.SystemSettings):
    revision: int = Field(ge=0)


class MailTest(BaseModel):
    recipient: str = Field(min_length=3, max_length=254)
    config: smtp.SmtpForm


class TemplateForm(BaseModel):
    subject: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=5000)


def role_out(role: Role, users: int = 0) -> dict:
    return {
        "id": role.id,
        "name": role.name,
        "description": role.description,
        "area": role.area,
        "builtin": role.builtin,
        "editable": role.id not in ("none", "sys_admin"),
        "permissions": sorted(authz.role_permissions(role)),
        "revision": role.revision,
        "users": users,
    }


def iso(value: datetime | None) -> str | None:
    return sessions.aware(value).isoformat() if value else None


def audit_page(db, area: str, *, event="", actor="", since=None, until=None, page=1) -> dict:
    """One page of the log. Names are resolved for display; the log itself only stores identifiers."""
    query = select(Audit).where(Audit.area == area)
    if event:
        query = query.where(Audit.event == event)
    if actor:
        ids = select(User.id).where(
            User.username.icontains(actor, autoescape=True) | User.display_name.icontains(actor, autoescape=True)
        )
        query = query.where(Audit.actor.in_(ids))
    if since:
        query = query.where(Audit.created_at >= since)
    if until:
        query = query.where(Audit.created_at < until)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    rows = list(db.scalars(query.order_by(Audit.id.desc()).offset((page - 1) * PAGE).limit(PAGE)))
    keys = {r.actor for r in rows if r.actor} | {r.subject for r in rows}
    names = dict(db.execute(select(User.id, User.username).where(User.id.in_(keys))).tuples().all()) if keys else {}
    return {
        "total": total,
        "page": page,
        "page_size": PAGE,
        "events": sorted(db.scalars(select(Audit.event).where(Audit.area == area).distinct())),
        "items": [
            {
                "id": r.id,
                "event": r.event,
                "subject": names.get(r.subject, r.subject),
                "actor": names.get(r.actor, r.actor) if r.actor else None,
                "details": r.details,
                "created_at": iso(r.created_at),
            }
            for r in rows
        ],
    }


def day(value: str) -> datetime | None:
    """ISO timestamp from the browser, which already converted the local day to UTC."""
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        raise HTTPException(422, "Ungültiges Datum.") from None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def router(deps: Deps) -> APIRouter:
    api = APIRouter(prefix="/api/sys")
    guard = deps.guard
    key = deps.settings.encryption_key

    @api.get("/roles")
    def roles(ctx: Ctx = Depends(guard("sys.roles.read"))):
        counts = dict(ctx.db.execute(select(User.role, func.count()).group_by(User.role)).tuples().all())
        rows = ctx.db.scalars(select(Role).order_by(Role.builtin.desc(), Role.name))
        return {
            "roles": [role_out(r, counts.get(r.id, 0)) for r in rows],
            "catalogue": [
                {"id": k, "area": area, "group": group, "label": label}
                for k, (area, group, label) in authz.PERMISSIONS.items()
            ],
        }

    @api.get("/roles/options")
    def role_options(ctx: Ctx = Depends(guard("sys.users.read"))):
        """Names for the account form, without granting access to the role page."""
        rows = ctx.db.scalars(select(Role).order_by(Role.builtin.desc(), Role.name))
        return [
            {"id": r.id, "name": r.name, "area": r.area, "grantable": authz.covers(ctx.permissions, r)} for r in rows
        ]

    def checked(ctx: Ctx, body: RoleForm) -> tuple[str, list[str]]:
        name = body.name.strip()
        if not name:
            raise HTTPException(400, "Name fehlt.")
        wrong = [p for p in body.permissions if p not in authz.PERMISSIONS or authz.PERMISSIONS[p][0] != body.area]
        if wrong:
            raise HTTPException(400, "Fachliche Rechte und Sys-Rechte können nicht in einer Rolle gemischt werden.")
        if body.area == authz.SYS and not set(body.permissions) <= ctx.permissions:
            raise HTTPException(403, "Sie können keine Sys-Rechte vergeben, die Ihnen selbst fehlen.")
        return name, sorted(set(body.permissions))

    @api.post("/roles", status_code=201)
    def create_role(body: RoleForm, ctx: Ctx = Depends(guard("sys.roles.write"))):
        name, permissions = checked(ctx, body)
        role = Role(
            id=create_id(),
            name=name,
            description=body.description.strip(),
            area=body.area,
            builtin=False,
            permissions=permissions,
            revision=1,
        )
        ctx.db.add(role)
        details = {"name": name, "bereich": body.area, "rechte": permissions}
        accounts.audit(ctx.db, "role_created", role.id, ctx.user.id, details)
        try:
            ctx.db.commit()
        except IntegrityError:
            raise HTTPException(409, "Dieser Rollenname ist bereits vergeben.") from None
        return role_out(role)

    def changeable(ctx: Ctx, role_id: str) -> Role:
        role = ctx.db.get(Role, role_id, with_for_update=True)
        if not role:
            raise HTTPException(404, "Rolle nicht vorhanden.")
        if role.id in ("none", "sys_admin"):
            raise HTTPException(403, "Diese Rolle ist fest vorgegeben.")
        if ctx.user.role == role.id:
            raise HTTPException(403, "Die eigene Rolle kann nicht geändert werden.")
        if not authz.covers(ctx.permissions, role):
            raise HTTPException(403, "Diese Rolle hat Sys-Rechte, die Ihnen fehlen.")
        return role

    @api.put("/roles/{role_id}")
    def change_role(role_id: str, body: RoleForm, ctx: Ctx = Depends(guard("sys.roles.write"))):
        role = changeable(ctx, role_id)
        if role.revision != body.revision:
            raise HTTPException(409, "Rolle wurde zwischenzeitlich geändert. Bitte neu laden.")
        if role.area != body.area:
            raise HTTPException(400, "Der Bereich einer Rolle kann nicht geändert werden.")
        name, permissions = checked(ctx, body)
        after = {"name": name, "description": body.description.strip(), "permissions": permissions}
        before = {k: getattr(role, k) for k in after}
        for k, v in after.items():
            setattr(role, k, v)
        role.revision += 1
        accounts.audit(ctx.db, "role_changed", role.id, ctx.user.id, accounts.changes(before, after))
        try:
            ctx.db.commit()
        except IntegrityError:
            raise HTTPException(409, "Dieser Rollenname ist bereits vergeben.") from None
        return role_out(role)

    @api.delete("/roles/{role_id}")
    def delete_role(role_id: str, ctx: Ctx = Depends(guard("sys.roles.write"))):
        role = changeable(ctx, role_id)
        if role.builtin:
            raise HTTPException(403, "Mitgelieferte Rollen können nicht gelöscht werden.")
        if ctx.db.scalar(select(User.id).where(User.role == role.id).limit(1)):
            raise HTTPException(409, "Die Rolle ist noch Konten zugewiesen.")
        accounts.audit(ctx.db, "role_deleted", role.id, ctx.user.id, {"name": role.name})
        ctx.db.delete(role)
        try:
            ctx.db.commit()
        except IntegrityError:
            raise HTTPException(409, "Die Rolle ist noch Konten zugewiesen.") from None
        return {"ok": True}

    def settings_out(db) -> dict:
        return settings_store.load(db).model_dump() | {
            "revision": settings_store.revision(db),
            "public_url": deps.settings.public_url,
        }

    @api.get("/settings")
    def read_settings(ctx: Ctx = Depends(guard("sys.settings.read"))):
        return settings_out(ctx.db)

    @api.put("/settings")
    def write_settings(body: SettingsForm, ctx: Ctx = Depends(guard("sys.settings.write"))):
        if body.revision != settings_store.revision(ctx.db):
            raise HTTPException(409, "Einstellungen wurden zwischenzeitlich geändert. Bitte neu laden.")
        if body.approval_default_days > body.approval_max_days:
            raise HTTPException(400, "Die Vorgabe für Freigaben darf nicht über der Höchstdauer liegen.")
        address = accounts.clean_email(body.review_mail_address)
        if address != body.review_mail_address.strip() or (body.review_mail_to != "reviewers" and not address):
            raise HTTPException(400, "Bitte eine gültige gemeinsame E-Mail-Adresse für Freigabeanfragen eingeben.")
        body.review_mail_address = address
        before = settings_store.load(ctx.db).model_dump()
        values = settings_store.SystemSettings.model_validate(body.model_dump(exclude={"revision"}))
        # An application without an address would not be shown anywhere.
        values.vamireo_apps = [a for a in values.vamireo_apps if a.url]
        settings_store.save(ctx.db, values)
        details = accounts.changes(before, values.model_dump())
        accounts.audit(ctx.db, "settings_updated", "settings", ctx.user.id, details)
        try:
            ctx.db.commit()
        except IntegrityError:
            raise HTTPException(409, "Einstellungen wurden zwischenzeitlich geändert. Bitte neu laden.") from None
        return settings_out(ctx.db)

    @api.get("/mail")
    def mail_read(ctx: Ctx = Depends(guard("sys.mail.read"))):
        return smtp.public(smtp.get_config(ctx.db))

    @api.put("/mail")
    def mail_write(body: smtp.SmtpForm, ctx: Ctx = Depends(guard("sys.mail.write"))):
        old = smtp.get_config(ctx.db, True)
        if old.revision != body.revision:
            raise HTTPException(409, "Konfiguration wurde zwischenzeitlich geändert. Bitte neu laden.")
        before = smtp.public(old)
        try:
            new = smtp.candidate(body, old, key)
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from None
        new.revision = old.revision + 1
        details = accounts.changes(before, smtp.public(new), hidden=("ca_certificates_pem",))
        if body.password is not None:
            details["password"] = "geändert"  # noqa: S105 - marker, not a value
        ctx.db.merge(new)
        accounts.audit(ctx.db, "mail_config_updated", "mail", ctx.user.id, details)
        ctx.db.commit()
        return smtp.public(new)

    @api.post("/mail/test")
    def mail_test(body: MailTest, request: Request, ctx: Ctx = Depends(guard("sys.mail.write"))):
        db = ctx.db
        recipient = accounts.clean_email(body.recipient)
        if not recipient:
            raise HTTPException(400, "Bitte eine gültige E-Mail-Adresse eingeben.")
        try:
            cfg = smtp.candidate(body.config, smtp.get_config(db), key, require_complete=True)
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from None
        actor = ctx.user.id
        throttle.attempt(db, deps.settings.signing_key, "mail-test", actor, 10)
        organization = db.get(Organization, 1)
        mail = smtp.OutgoingMail(
            recipient,
            f"{outbox.PRODUCT}: Testnachricht",
            "Diese Testnachricht bestätigt, dass der E-Mail-Versand eingerichtet ist.\n\n"
            + (organization.name if organization else ""),
            outbox.make_message_id(cfg.from_address),
        )
        try:
            smtp.send(cfg, key, mail)
        except smtp.SmtpError as exc:
            accounts.audit(db, "mail_test_failed", "mail", actor)
            db.commit()
            raise HTTPException(400, str(exc)) from None
        accounts.audit(db, "mail_test_success", "mail", actor)
        db.commit()
        return {"ok": True}

    def template_out(db, name: str) -> dict:
        subject, body, custom = templates.current(db, name)
        template = templates.TEMPLATES[name]
        return {
            "key": name,
            "label": template.label,
            "subject": subject,
            "body": body,
            "custom": custom,
            "placeholders": [
                {"name": k, "description": v, "required": k in template.required}
                for k, v in template.placeholders.items()
            ],
        }

    def known(name: str) -> str:
        if name not in templates.TEMPLATES:
            raise HTTPException(404, "Vorlage nicht vorhanden.")
        return name

    def validated(name: str, body: TemplateForm) -> None:
        try:
            templates.validate(known(name), body.subject, body.body)
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from None

    @api.get("/mail/templates")
    def mail_templates(ctx: Ctx = Depends(guard("sys.mail.read"))):
        return [template_out(ctx.db, name) for name in templates.TEMPLATES]

    @api.put("/mail/templates/{name}")
    def write_template(name: str, body: TemplateForm, ctx: Ctx = Depends(guard("sys.mail.write"))):
        validated(name, body)
        subject, text, _ = templates.current(ctx.db, name)
        ctx.db.merge(MailTemplate(key=name, subject=body.subject.strip(), body=body.body, updated_at=now()))
        details = accounts.changes({"subject": subject, "body": text}, body.model_dump(), hidden=("body",))
        accounts.audit(ctx.db, "mail_template_updated", name, ctx.user.id, details)
        ctx.db.commit()
        return template_out(ctx.db, name)

    @api.delete("/mail/templates/{name}")
    def reset_template(name: str, ctx: Ctx = Depends(guard("sys.mail.write"))):
        override = ctx.db.get(MailTemplate, known(name))
        if override:
            ctx.db.delete(override)
            accounts.audit(ctx.db, "mail_template_reset", name, ctx.user.id)
            ctx.db.commit()
        return template_out(ctx.db, name)

    @api.post("/mail/templates/{name}/preview")
    def preview(name: str, body: TemplateForm, ctx: Ctx = Depends(guard("sys.mail.read"))):
        validated(name, body)
        rendered = templates.fill(body.subject, body.body, templates.SAMPLES)
        return {"subject": rendered.subject, "body": rendered.body}

    @api.get("/mail/log")
    def mail_log(
        status: Literal["", "pending", "sending", "sent", "failed"] = "",
        template: str = "",
        recipient: str = "",
        page: int = 1,
        ctx: Ctx = Depends(guard("sys.mail.log")),
    ):
        page = min(max(page, 1), 100_000)
        query = select(MailMessage)
        if status:
            query = query.where(MailMessage.status == status)
        if template:
            query = query.where(MailMessage.template_key == template)
        if recipient:
            query = query.where(MailMessage.recipient.icontains(recipient, autoescape=True))
        total = ctx.db.scalar(select(func.count()).select_from(query.subquery()))
        rows = ctx.db.scalars(
            query.order_by(MailMessage.created_at.desc(), MailMessage.id).offset((page - 1) * PAGE).limit(PAGE)
        )
        return {
            "total": total,
            "page": page,
            "page_size": PAGE,
            "items": [
                {
                    "id": m.id,
                    "recipient": m.recipient,
                    "template": templates.TEMPLATES[m.template_key].label
                    if m.template_key in templates.TEMPLATES
                    else m.template_key,
                    "status": m.status,
                    "attempts": m.attempts,
                    "max_attempts": m.max_attempts,
                    "last_error": m.last_error,
                    "created_at": iso(m.created_at),
                    "sent_at": iso(m.sent_at),
                    "next_attempt_at": iso(m.next_attempt_at),
                }
                for m in rows
            ],
        }

    @api.get("/mail/log/{message_id}/content")
    def mail_content(message_id: str, ctx: Ctx = Depends(guard("sys.mail.content"))):
        message = ctx.db.get(MailMessage, message_id)
        if not message:
            raise HTTPException(404, "E-Mail nicht vorhanden.")
        accounts.audit(ctx.db, "mail_content_viewed", message.id, ctx.user.id)
        ctx.db.commit()
        return {"subject": message.subject, "body": message.body}

    @api.post("/mail/log/{message_id}/resend")
    def resend(message_id: str, ctx: Ctx = Depends(guard("sys.mail.log"))):
        message = ctx.db.get(MailMessage, message_id, with_for_update=True)
        if not message:
            raise HTTPException(404, "E-Mail nicht vorhanden.")
        if message.status not in ("failed", "sent"):
            raise HTTPException(409, "Die E-Mail wartet bereits auf den Versand.")
        if not smtp.get_config(ctx.db).enabled:
            raise HTTPException(409, "Der E-Mail-Versand ist ausgeschaltet.")
        outbox.requeue(message)
        accounts.audit(ctx.db, "mail_resent", message.id, ctx.user.id)
        ctx.db.commit()
        return {"ok": True}

    @api.get("/audit")
    def audit(
        event: str = "",
        actor: str = "",
        since: str = "",
        until: str = "",
        page: int = 1,
        ctx: Ctx = Depends(guard("sys.audit.read")),
    ):
        # Area "sys" only: target URLs, domains and link identifiers stay with the domain roles.
        page = min(max(page, 1), 100_000)
        return audit_page(ctx.db, "sys", event=event, actor=actor, since=day(since), until=day(until), page=page)

    return api
