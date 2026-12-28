"""Pilot CLI: only via privileged Docker host."""

import argparse
import secrets

from cryptography.fernet import Fernet
from sqlalchemy import select

from . import maintenance
from .authn import accounts
from .authn.passwords import hash_password
from .authn.sessions import revoke_all
from .config import Settings
from .models import Link, Organization, Rule, User, now
from .security import normalize_host
from .service import decide, sessions, status


def main():
    parser = argparse.ArgumentParser(description="VAMIREO.linkprotect – lokale Pilotverwaltung")
    commands = parser.add_subparsers(dest="command", required=True)
    bootstrap = commands.add_parser("bootstrap-admin")
    bootstrap.add_argument("--username", default="admin")
    commands.add_parser("list")
    commands.add_parser("purge")
    for name in ("reset-mfa", "reset-password"):
        commands.add_parser(name, help="Notfallweg für lokale Konten").add_argument("username")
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
                print(link.id, link.host.replace(".", "[.]"), status(db, link), link.expires_at.isoformat())
        elif args.command == "purge":
            print("Bereinigt:", maintenance.cleanup(db))
        elif args.command in ("reset-mfa", "reset-password"):
            user = db.scalar(select(User).where(User.username == args.username.strip().lower()))
            if not user or user.source != "local":
                parser.error("Lokales Konto nicht vorhanden.")
            if args.command == "reset-mfa":
                user.mfa_secret, user.mfa_step, user.recovery_hashes = None, None, []
                message = "Zwei-Faktor zurückgesetzt. Neueinrichtung bei der nächsten Anmeldung."
            else:
                password = secrets.token_urlsafe(24)
                user.password_hash = hash_password(password)
                user.password_change_required = True
                message = "Einmaliges Startpasswort (sofort ändern): " + password
            revoke_all(db, user.id)
            accounts.audit(
                db,
                "mfa_reset" if args.command == "reset-mfa" else "password_reset",
                user.id,
                details={"weg": "Kommandozeile"},
            )
            db.commit()
            print(message)
        elif args.command == "rule":
            host = normalize_host(args.host)
            prev = db.get(Rule, host)
            if args.action == "remove":
                if prev:
                    db.delete(prev)
            else:
                db.merge(Rule(host=host, action=args.action, note="Kommandozeile"))
            accounts.audit(db, "rule_" + args.action, host, area="work")
            db.commit()
        else:
            link = db.get(Link, args.id)
            if not link:
                parser.error("Link nicht vorhanden")
            if args.command == "inspect":
                print("Vertraulich – nicht kopieren oder öffnen:")
                print(repr(Fernet(settings.encryption_key).decrypt(link.ciphertext).decode()))
            else:
                action = "allow" if args.command == "approve" else "deny"
                try:
                    result = decide(db, settings, link, action, None)
                except ValueError as exc:
                    parser.error(str(exc))
                db.commit()
                print("Status:", result)


if __name__ == "__main__":
    main()
