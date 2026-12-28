#!/bin/sh
# Verschluesseltes Backup von Datenbank und Schluesseln: scripts/backup.sh
. "$(dirname "$0")/lib.sh"
umask 077 # Geheimnisse und Datenbankinhalte nur fuer den Eigentuemer
need docker gpg tar
[ -e .env ] || die ".env fehlt."
[ -s "$PASSPHRASE_FILE" ] || die "Backup-Kennwort fehlt: $PASSPHRASE_FILE"

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT INT TERM
docker compose exec -T db sh -c 'pg_dump -Fc -U "$POSTGRES_USER" "$POSTGRES_DB"' >"$work/database.dump"
[ -s "$work/database.dump" ] || die "Datenbank konnte nicht gesichert werden."
# Ohne die Schluessel aus .env sind Zieladressen und Zugangsdaten im Backup nicht lesbar.
cp .env "$work/env"
cp VERSION "$work/VERSION"
[ ! -e secrets/kerberos.keytab ] || cp secrets/kerberos.keytab "$work/"

mkdir -p "$BACKUP_DIR"
target="$BACKUP_DIR/linkprotect-$(cat VERSION)-$(date -u +%Y%m%dT%H%M%SZ).tar.gpg"
tar -C "$work" -cf - . | gpg --batch --yes --quiet --pinentry-mode loopback --symmetric \
  --cipher-algo AES256 --passphrase-file "$PASSPHRASE_FILE" --output "$target.tmp"
# Erst nach erfolgreicher Probe-Entschluesselung gilt das Backup.
gpg --batch --quiet --pinentry-mode loopback --passphrase-file "$PASSPHRASE_FILE" --decrypt "$target.tmp" |
  tar -tf - | grep -q 'database.dump' || die "Backup ist nicht lesbar."
mv "$target.tmp" "$target"
echo "$target"
