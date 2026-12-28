"""Everything a signed-in person manages for themselves, independent of roles."""

import hashlib

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy import func, select, update

from app import authz, notify, service, settings_store
from app.admin_api import iso
from app.authn import accounts, mfa
from app.branding import MAX_LOGO
from app.deps import SIGNED_IN, Ctx, Deps, body_reader
from app.models import Link, LinkRequest, Notification, User, now
from app.sys_api import Code, checked_image


class MailPrefs(BaseModel):
    mail_prefs: dict[str, bool] = Field(max_length=20)


def router(deps: Deps) -> APIRouter:
    api = APIRouter(prefix="/api/me")
    guard, settings = deps.guard, deps.settings

    def kinds(ctx: Ctx) -> list[dict]:
        prefs = ctx.user.mail_prefs or {}
        shared = settings_store.load(ctx.db).review_mail_to == "shared"
        return [
            {
                "kind": kind,
                "label": label,
                "mail": prefs.get(kind, True),
                "shared": shared and kind == "review_requested",
            }
            for kind, (label, needed, template) in notify.KINDS.items()
            if template and (needed is None or needed in ctx.permissions)
        ]

    @api.get("/profile")
    def profile(ctx: Ctx = Depends(guard(SIGNED_IN))):
        return accounts.public(ctx.user) | {
            "mail_kinds": kinds(ctx),
            "recovery_codes_left": len(ctx.user.recovery_hashes or []),
        }

    @api.put("/mail-prefs")
    def write_prefs(body: MailPrefs, ctx: Ctx = Depends(guard(SIGNED_IN))):
        allowed = {k["kind"] for k in kinds(ctx)}
        ctx.user.mail_prefs = {k: v for k, v in body.mail_prefs.items() if k in allowed}
        ctx.db.commit()
        return kinds(ctx)

    @api.get("/apps")
    def apps(ctx: Ctx = Depends(guard(SIGNED_IN))):
        return [a.model_dump() for a in settings_store.load(ctx.db).vamireo_apps]

    @api.put("/avatar")
    def upload_avatar(
        ctx: Ctx = Depends(guard(SIGNED_IN)),
        data: bytes = Depends(body_reader(MAX_LOGO, "Das Profilbild darf höchstens 1 MB groß sein.")),
    ):
        image = checked_image(data, "Profilbild")
        ctx.user.avatar = image
        ctx.user.avatar_version = hashlib.sha256(image).hexdigest()[:16]
        ctx.db.commit()
        return {"avatar_version": ctx.user.avatar_version}

    @api.delete("/avatar")
    def delete_avatar(ctx: Ctx = Depends(guard(SIGNED_IN))):
        ctx.user.avatar = None
        ctx.user.avatar_version = None
        ctx.db.commit()
        return {"avatar_version": None}

    @api.get("/avatars/{user_id}")
    def avatar(user_id: str, ctx: Ctx = Depends(guard(SIGNED_IN))):
        """Pictures of other people are visible to every signed-in person (TA-I02)."""
        image = ctx.db.scalar(select(User.avatar).where(User.id == user_id))
        if not image:
            raise HTTPException(404, "Kein Profilbild.")
        return Response(image, media_type="image/png")

    def throttled(ctx: Ctx, request: Request) -> None:
        # Counting commits and releases the locks; take them again so that codes stay single-use.
        deps.rate(ctx.db, request, ctx.user.id, "mfa")
        ctx.db.refresh(ctx.user, with_for_update=True)
        ctx.db.refresh(ctx.sess, with_for_update=True)

    # Renewal of the second factor. The old one stays valid until the new one is confirmed.
    def second_factor(ctx: Ctx, request: Request, code: str) -> None:
        user_id = ctx.user.id
        throttled(ctx, request)
        if ctx.user.source != "local" or not ctx.user.mfa_secret:
            raise HTTPException(400, "Nur lokale Konten haben eine Zwei-Faktor-Anmeldung.")
        secret = mfa.decrypt(ctx.user.mfa_secret, settings.encryption_key)
        if not mfa.verify_code(secret, code, ctx.user) and not mfa.consume_recovery(
            ctx.user, settings.signing_key, code
        ):
            accounts.audit(ctx.db, "mfa_failed", user_id, user_id)
            ctx.db.commit()
            raise HTTPException(400, "Code ungültig oder bereits verwendet.")

    @api.post("/mfa/start")
    def mfa_start(body: Code, request: Request, ctx: Ctx = Depends(guard(SIGNED_IN))):
        second_factor(ctx, request, body.code)
        secret = mfa.make_secret()
        ctx.sess.pending_mfa = mfa.encrypt(secret, settings.encryption_key)
        ctx.db.commit()
        return {"manual_key": secret}

    @api.get("/mfa/qr")
    def mfa_qr(ctx: Ctx = Depends(guard(SIGNED_IN))):
        if not ctx.sess.pending_mfa:
            raise HTTPException(404, "Einrichtung nicht gestartet.")
        secret = mfa.decrypt(ctx.sess.pending_mfa, settings.encryption_key)
        return Response(mfa.provisioning_png(ctx.user.username, secret), media_type="image/png")

    @api.post("/mfa/confirm")
    def mfa_confirm(body: Code, request: Request, ctx: Ctx = Depends(guard(SIGNED_IN))):
        throttled(ctx, request)
        if not ctx.sess.pending_mfa:
            raise HTTPException(409, "Einrichtung nicht gestartet.")
        ctx.user.mfa_step = None
        if not mfa.verify_code(mfa.decrypt(ctx.sess.pending_mfa, settings.encryption_key), body.code, ctx.user):
            raise HTTPException(400, "Code ungültig oder bereits verwendet.")
        ctx.user.mfa_secret, ctx.sess.pending_mfa = ctx.sess.pending_mfa, None
        codes, ctx.user.recovery_hashes = mfa.recovery_codes(settings.signing_key)
        accounts.audit(ctx.db, "mfa_enrolled", ctx.user.id, ctx.user.id)
        ctx.db.commit()
        return {"recovery_codes": codes}

    @api.post("/mfa/recovery-codes")
    def new_codes(body: Code, request: Request, ctx: Ctx = Depends(guard(SIGNED_IN))):
        second_factor(ctx, request, body.code)
        codes, ctx.user.recovery_hashes = mfa.recovery_codes(settings.signing_key)
        accounts.audit(ctx.db, "recovery_codes_renewed", ctx.user.id, ctx.user.id)
        ctx.db.commit()
        return {"recovery_codes": codes}

    @api.get("/notifications")
    def notifications(ctx: Ctx = Depends(guard(SIGNED_IN))):
        mine = Notification.user_id == ctx.user.id
        rows = ctx.db.scalars(select(Notification).where(mine).order_by(Notification.id.desc()).limit(30))
        return {
            "unread": ctx.db.scalar(
                select(func.count()).select_from(Notification).where(mine, Notification.read_at.is_(None))
            ),
            "items": [
                {
                    "id": n.id,
                    "kind": n.kind,
                    "text": n.text,
                    "target": n.target,
                    "created_at": iso(n.created_at),
                    "read": n.read_at is not None,
                }
                for n in rows
            ],
        }

    @api.post("/notifications/read")
    def read_all(ctx: Ctx = Depends(guard(SIGNED_IN))):
        ctx.db.execute(
            update(Notification)
            .where(Notification.user_id == ctx.user.id, Notification.read_at.is_(None))
            .values(read_at=now())
        )
        ctx.db.commit()
        return {"ok": True}

    @api.post("/notifications/{notification_id}/read")
    def read_one(notification_id: int, ctx: Ctx = Depends(guard(SIGNED_IN))):
        row = ctx.db.get(Notification, notification_id)
        if not row or row.user_id != ctx.user.id:
            raise HTTPException(404, "Benachrichtigung nicht vorhanden.")
        row.read_at = row.read_at or now()
        ctx.db.commit()
        return {"ok": True}

    @api.get("/requests")
    def requests(ctx: Ctx = Depends(guard(SIGNED_IN))):
        """Own review requests. The reference leads back to the warning portal, never to the target."""
        if authz.is_sys(ctx.db, ctx.user):
            return []
        query, _ = service.with_status(now())
        rows = ctx.db.execute(
            query.add_columns(LinkRequest.created_at.label("asked_at"))
            .join(LinkRequest, LinkRequest.link_id == Link.id)
            .where(LinkRequest.user_id == ctx.user.id)
            .order_by(LinkRequest.created_at.desc())
            .limit(200)
        )
        return [
            {
                "id": link.id,
                "domain": link.host,
                "status": status,
                "requested_at": iso(asked_at),
                "expires_at": iso(link.expires_at),
                "portal_url": service.portal_url(settings, link.id),
            }
            for link, status, asked_at in rows
        ]

    return api
