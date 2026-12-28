"""Domain area: overview, links, approvals, domain rules, statistics and domain log."""

from datetime import timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select

from app import service, settings_store
from app.admin_api import PAGE, audit_page, day, iso
from app.authn.accounts import audit
from app.deps import Ctx, Deps
from app.models import DailyStat, Link, LinkRequest, Rule, UrlDecision, User, now
from app.security import normalize_host

METRICS = ("registered", "requested", "approved", "denied", "released")


class LinkDecision(BaseModel):
    decision: Literal["approve", "deny"]
    days: int | None = Field(default=None, ge=1, le=365)
    note: str = Field(default="", max_length=300)


class RuleForm(BaseModel):
    host: str = Field(min_length=3, max_length=253)
    action: Literal["allow", "deny"]
    note: str = Field(default="", max_length=300)
    days: int | None = Field(default=None, ge=1, le=3650)


class RuleImport(BaseModel):
    hosts: list[str] = Field(min_length=1, max_length=5000)
    note: str = Field(default="", max_length=300)


def router(deps: Deps) -> APIRouter:
    api = APIRouter(prefix="/api/work")
    guard, settings = deps.guard, deps.settings

    def names(db, ids) -> dict[str, str]:
        wanted = {i for i in ids if i}
        rows = db.execute(select(User.id, User.display_name).where(User.id.in_(wanted))) if wanted else []
        return {i: n for i, n in rows}

    @api.get("/overview")
    def overview(ctx: Ctx = Depends(guard("link.read"))):
        query, status = service.with_status(now())
        counts = dict(
            ctx.db.execute(query.with_only_columns(status, func.count(), maintain_column_froms=True).group_by(status))
            .tuples()
            .all()
        )
        soon = now() + timedelta(days=3)
        limits = settings_store.load(ctx.db)
        return {
            "approval_days": {
                "default": min(limits.approval_default_days, limits.approval_max_days),
                "max": limits.approval_max_days,
            },
            "status": {name: counts.get(name, 0) for name in service.STATUSES},
            "expiring_approvals": ctx.db.scalar(
                select(func.count())
                .select_from(UrlDecision)
                .where(UrlDecision.action == "allow", UrlDecision.expires_at > now(), UrlDecision.expires_at <= soon)
            ),
            "rules": ctx.db.scalar(
                select(func.count()).select_from(Rule).where(service.active(Rule.expires_at, now()))
            ),
        }

    @api.get("/links")
    def links(
        status: Literal["", "review", "requested", "approved", "blocked"] = "",
        domain: str = "",
        page: int = 1,
        ctx: Ctx = Depends(guard("link.read")),
    ):
        page = min(max(page, 1), 100_000)
        query, column = service.with_status(now())
        if status:
            query = query.where(column == status)
        if domain:
            wanted = domain.strip().lower().replace("[.]", ".")
            query = query.where(Link.host.contains(wanted, autoescape=True))
        total = ctx.db.scalar(select(func.count()).select_from(query.subquery()))
        # Oldest request first, otherwise newest link first.
        order = (Link.requested_at.asc(),) if status == "requested" else (Link.created_at.desc(),)
        rows = ctx.db.execute(query.order_by(*order, Link.id).offset((page - 1) * PAGE).limit(PAGE)).all()
        ids = [link.id for link, _ in rows]
        asked: dict[str, list[str]] = {}
        for link_id, name in ctx.db.execute(
            select(LinkRequest.link_id, User.display_name)
            .join(User, User.id == LinkRequest.user_id)
            .where(LinkRequest.link_id.in_(ids))
            .order_by(User.display_name)
        ):
            asked.setdefault(link_id, []).append(name)
        return {
            "total": total,
            "page": page,
            "page_size": PAGE,
            "items": [
                {
                    "id": link.id,
                    "domain": service.defang(link.host),
                    "secure": link.scheme == "https",
                    "status": state,
                    "requested_by": asked.get(link.id, []),
                    "requested_at": iso(link.requested_at),
                    "created_at": iso(link.created_at),
                    "expires_at": iso(link.expires_at),
                }
                for link, state in rows
            ],
        }

    def existing(ctx: Ctx, link_id: str) -> Link:
        link = service.available(ctx.db, link_id, lock=True)
        if not link:
            raise HTTPException(404, "Link nicht verfügbar.")
        return link

    @api.post("/links/{link_id}/inspect")
    def inspect_link(link_id: str, ctx: Ctx = Depends(guard("link.inspect"))):
        link = existing(ctx, link_id)
        audit(ctx.db, "link_inspected", link.id, ctx.user.id, area="work")
        ctx.db.commit()
        return {"defanged_url": service.defang(service.target(settings, link))}

    @api.post("/links/{link_id}/decision")
    def decision(link_id: str, body: LinkDecision, ctx: Ctx = Depends(guard("link.decide"))):
        link = existing(ctx, link_id)
        action = "allow" if body.decision == "approve" else "deny"
        try:
            result = service.decide(ctx.db, settings, link, action, ctx.user.id, days=body.days, note=body.note)
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from None
        ctx.db.commit()
        return {"status": result}

    @api.get("/decisions")
    def decisions(page: int = 1, ctx: Ctx = Depends(guard("link.read"))):
        page = min(max(page, 1), 100_000)
        query = select(UrlDecision).where(service.active(UrlDecision.expires_at, now()))
        total = ctx.db.scalar(select(func.count()).select_from(query.subquery()))
        rows = list(
            ctx.db.scalars(
                query.order_by(UrlDecision.created_at.desc(), UrlDecision.url_hash)
                .offset((page - 1) * PAGE)
                .limit(PAGE)
            )
        )
        people = names(ctx.db, [d.decided_by for d in rows])
        return {
            "total": total,
            "page": page,
            "page_size": PAGE,
            "items": [
                {
                    "id": d.url_hash,
                    "domain": service.defang(d.host),
                    "action": d.action,
                    "note": d.note,
                    "decided_by": people.get(d.decided_by or ""),
                    "created_at": iso(d.created_at),
                    "expires_at": iso(d.expires_at),
                }
                for d in rows
            ],
        }

    @api.delete("/decisions/{digest}")
    def revoke(digest: str, ctx: Ctx = Depends(guard("link.decide"))):
        if not service.revoke(ctx.db, digest, ctx.user.id):
            raise HTTPException(404, "Entscheidung nicht vorhanden.")
        ctx.db.commit()
        return {"ok": True}

    def rule_out(rule: Rule, people: dict[str, str]) -> dict:
        return {
            "host": rule.host,
            "domain": service.defang(rule.host),
            "action": rule.action,
            "note": rule.note,
            "created_by": people.get(rule.created_by or ""),
            "created_at": iso(rule.created_at),
            "expires_at": iso(rule.expires_at),
        }

    @api.get("/rules")
    def rules(
        action: Literal["", "allow", "deny"] = "",
        domain: str = "",
        page: int = 1,
        ctx: Ctx = Depends(guard("rule.read")),
    ):
        page = min(max(page, 1), 100_000)
        query = select(Rule).where(service.active(Rule.expires_at, now()))
        if action:
            query = query.where(Rule.action == action)
        if domain:
            query = query.where(Rule.host.contains(domain.strip().lower().replace("[.]", "."), autoescape=True))
        total = ctx.db.scalar(select(func.count()).select_from(query.subquery()))
        rows = list(ctx.db.scalars(query.order_by(Rule.host).offset((page - 1) * PAGE).limit(PAGE)))
        people = names(ctx.db, [r.created_by for r in rows])
        return {
            "total": total,
            "page": page,
            "page_size": PAGE,
            "items": [rule_out(r, people) for r in rows],
        }

    @api.put("/rules")
    def write_rule(body: RuleForm, ctx: Ctx = Depends(guard("rule.write"))):
        try:
            host = normalize_host(body.host.strip().replace("[.]", "."))
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from None
        old = ctx.db.get(Rule, host, with_for_update=True)
        details = {"aktion": {"vorher": old.action if old else None, "nachher": body.action}, "tage": body.days}
        rule = ctx.db.merge(
            Rule(
                host=host,
                action=body.action,
                note=body.note.strip(),
                expires_at=now() + timedelta(days=body.days) if body.days else None,
                created_by=ctx.user.id,
                created_at=now(),
            )
        )
        audit(ctx.db, "rule_" + body.action, host, ctx.user.id, details, "work")
        ctx.db.commit()
        return rule_out(rule, {ctx.user.id: ctx.user.display_name})

    @api.post("/rules/import")
    def import_rules(body: RuleImport, ctx: Ctx = Depends(guard("rule.write"))):
        """Locally maintained threat data: many exact domains to block at once. Existing rules stay."""
        hosts, invalid = set(), 0
        for value in body.hosts:
            try:
                hosts.add(normalize_host(value.strip().replace("[.]", ".")))
            except ValueError:
                invalid += 1
        present = set(ctx.db.scalars(select(Rule.host).where(Rule.host.in_(hosts)))) if hosts else set()
        for host in sorted(hosts - present):
            ctx.db.add(Rule(host=host, action="deny", note=body.note.strip(), created_by=ctx.user.id))
        added = len(hosts - present)
        details = {"neu": added, "vorhanden": len(present), "ungueltig": invalid}
        audit(ctx.db, "rules_imported", "rules", ctx.user.id, details, "work")
        ctx.db.commit()
        return {"added": added, "existing": len(present), "invalid": invalid}

    @api.delete("/rules/{host}")
    def delete_rule(host: str, ctx: Ctx = Depends(guard("rule.write"))):
        rule = ctx.db.get(Rule, host, with_for_update=True)
        if not rule:
            raise HTTPException(404, "Regel nicht vorhanden.")
        audit(ctx.db, "rule_remove", host, ctx.user.id, {"aktion": rule.action}, "work")
        ctx.db.delete(rule)
        ctx.db.commit()
        return {"ok": True}

    @api.get("/stats")
    def stats(days: Literal["30", "90", "365"] = "30", ctx: Ctx = Depends(guard("stats.read"))):
        today = now().astimezone(service.LOCAL).date()
        first = today - timedelta(days=int(days) - 1)
        found = {(r.day, r.metric): r.count for r in ctx.db.scalars(select(DailyStat).where(DailyStat.day >= first))}
        series = []
        for offset in range(int(days)):
            current = first + timedelta(days=offset)
            series.append({"day": current.isoformat()} | {m: found.get((current, m), 0) for m in METRICS})
        top = ctx.db.execute(
            select(Link.host, func.count().label("n"))
            .where(Link.expires_at > now())
            .group_by(Link.host)
            .order_by(func.count().desc(), Link.host)
            .limit(10)
        )
        return {
            "totals": {m: sum(row[m] for row in series) for m in METRICS},
            "series": series,
            "top_domains": [{"domain": service.defang(host), "count": n} for host, n in top],
        }

    @api.get("/audit")
    def work_audit(
        event: str = "",
        actor: str = "",
        since: str = "",
        until: str = "",
        page: int = 1,
        ctx: Ctx = Depends(guard("link.audit")),
    ):
        page = min(max(page, 1), 100_000)
        return audit_page(ctx.db, "work", event=event, actor=actor, since=day(since), until=day(until), page=page)

    return api
