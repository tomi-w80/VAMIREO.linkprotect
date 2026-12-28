"""Pilot CLI: only via privileged Docker host."""

import argparse
import secrets
from datetime import timedelta

from cryptography.fernet import Fernet
from sqlalchemy import delete, select

from .authn import accounts
from .config import Settings
from .models import Attempt, Audit, Link, Organization, Rule, User, UserSession, now
from .security import normalize_host
from .service import sessions


def main():
    parser = argparse.ArgumentParser(description="VAMIREO.linkprotect – lokale Pilotverwaltung")
    commands = parser.add_subparsers(dest="command", required=True)
    bootstrap = commands.add_parser("bootstrap-admin")
    bootstrap.add_argument("--username", default="admin")
    commands.add_parser("list")
    commands.add_parser("purge")
    for action in ("approve", "deny", "inspect"):
        commands.add_parser(action).add_argument("id")
    rule = commands.add_parser("rule")
    rule.add_argument("action", choices=["allow", "deny", "remove"])
    rule.add_argument("host")
    args = parser.parse_args()
    settings = Settings.from_env()
    with sessions(settings)() as db:
        if args.command == "bootstrap-admin":
            db.get(Organization, 1, with_for_update=True)
            if db.scalar(select(User.id).where(User.role == "sys_admin").limit(1)):
                parser.error("Ein Sys-Administrator existiert bereits.")
            password = secrets.token_urlsafe(24)
            user = accounts.new_user(args.username, "Systemadministration", password, "sys_admin")
            db.add(user)
            accounts.audit(db, "bootstrap_admin", user.id)
            db.commit()
            print("Einmaliges Startpasswort (bitte sicher verwahren und sofort ändern):", password)
        elif args.command == "list":
            for link in db.scalars(select(Link).where(Link.expires_at > now()).order_by(Link.created_at.desc())):
                print(link.id, link.host.replace(".", "[.]"), link.state, link.expires_at.isoformat())
        elif args.command == "purge":
            count = db.execute(delete(Link).where(Link.expires_at <= now())).rowcount
            db.execute(delete(UserSession).where(UserSession.absolute_until <= now()))
            db.execute(delete(Attempt).where(Attempt.window_start < now() - timedelta(days=1)))
            db.commit()
            print(f"{count} abgelaufene Links entfernt; alte Sitzungen und Anmeldezähler bereinigt.")
        elif args.command == "rule":
            host = normalize_host(args.host)
            prev = db.get(Rule, host)
            if args.action == "remove":
                if prev:
                    db.delete(prev)
            else:
                db.merge(Rule(host=host, action=args.action))
            db.add(Audit(event="rule_" + args.action, subject=host))
            db.commit()
        else:
            link = db.get(Link, args.id)
            if not link:
                parser.error("Link nicht vorhanden")
            if args.command == "inspect":
                print("Vertraulich – nicht kopieren oder öffnen:")
                print(repr(Fernet(settings.encryption_key).decrypt(link.ciphertext).decode()))
            else:
                link.state = "approved" if args.command == "approve" else "denied"
                db.add(Audit(event=args.command, subject=link.id))
                db.commit()


if __name__ == "__main__":
    main()
