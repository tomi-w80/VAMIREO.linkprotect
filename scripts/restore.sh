#!/bin/sh
# Wiederherstellung: scripts/restore.sh backups/DATEI.tar.gpg [--yes]
# Ersetzt den gesamten Datenbestand durch den Stand des Backups.
. "$(dirname "$0")/lib.sh"
umask 077 # Geheimnisse und Datenbankinhalte nur fuer den Eigentuemer
need docker gpg tar
[ $# -ge 1 ] && [ -r "$1" ] || die "Bitte eine Backup-Datei angeben."
[ -s "$PASSPHRASE_FILE" ] || die "Backup-Kennwort fehlt: $PASSPHRASE_FILE"
started=$(date +%s)

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT INT TERM
gpg --batch --quiet --pinentry-mode loopback --passphrase-file "$PASSPHRASE_FILE" --output "$work/backup.tar" --decrypt "$1" ||
  die "Backup kann nicht entschluesselt werden."
tar -C "$work" -xf "$work/backup.tar"
[ -s "$work/database.dump" ] && [ -s "$work/env" ] || die "Backup ist unvollstaendig."
echo "Backup von Version $(cat "$work/VERSION"), installiert ist $(cat VERSION)."
newest=$(printf '%s\n%s\n' "$(cat "$work/VERSION")" "$(cat VERSION)" | sort -V | tail -n 1)
[ "$newest" = "$(cat VERSION)" ] || die "Das Backup stammt aus einer neueren Version. Bitte zuerst diese Version installieren."

if [ -e .env ]; then
  for key in TOKEN_SIGNING_KEY URL_ENCRYPTION_KEY; do
    [ "$(env_value $key)" = "$(env_value $key "$work/env")" ] ||
      die "$key in .env passt nicht zum Backup. Bitte .env sichern und entfernen; sie wird dann aus dem Backup uebernommen."
  done
fi
if [ "${2:-}" != "--yes" ]; then
  printf 'Alle aktuellen Daten werden ersetzt. Zum Fortfahren WIEDERHERSTELLEN eingeben: '
  read -r answer
  [ "$answer" = WIEDERHERSTELLEN ] || die "Abgebrochen."
fi
if [ ! -e .env ]; then
  cp "$work/env" .env
  echo ".env aus dem Backup uebernommen."
fi
if [ -e "$work/kerberos.keytab" ] && [ ! -e secrets/kerberos.keytab ]; then
  mkdir -p secrets
  cp "$work/kerberos.keytab" secrets/
fi

docker compose stop proxy worker scheduler backend >/dev/null 2>&1 || true
docker compose up -d --wait db
docker compose exec -T db sh -c 'dropdb --force --if-exists -U "$POSTGRES_USER" --maintenance-db=postgres "$POSTGRES_DB" && createdb -U "$POSTGRES_USER" --maintenance-db=postgres "$POSTGRES_DB"'
docker compose exec -T db sh -c 'pg_restore --exit-on-error --no-owner -U "$POSTGRES_USER" -d "$POSTGRES_DB"' <"$work/database.dump"
start_and_wait
echo "Wiederherstellung abgeschlossen nach $(($(date +%s) - started)) Sekunden."
