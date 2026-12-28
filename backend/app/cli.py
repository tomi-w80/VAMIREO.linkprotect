"""Pilot CLI: only via privileged Docker host. No Web administration yet."""
import argparse
from datetime import timezone
from sqlalchemy import select, delete
from .models import Link, Rule, Audit, now
from .security import normalize_host
from .config import Settings
from .service import sessions
from cryptography.fernet import Fernet

def main():
    parser = argparse.ArgumentParser(description="VAMIREO.linkprotect – lokale Pilotverwaltung")
    commands = parser.add_subparsers(dest="command", required=True)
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
        if args.command == "list":
            for link in db.scalars(select(Link).where(Link.expires_at > now()).order_by(Link.created_at.desc())):
                print(link.id, link.host.replace(".", "[.]"), link.state, link.expires_at.isoformat())
        elif args.command == "purge":
            count = db.execute(delete(Link).where(Link.expires_at <= now())).rowcount
            db.commit()
            print(f"{count} abgelaufene Links entfernt.")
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
