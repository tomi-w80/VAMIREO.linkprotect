#!/bin/sh
# Update: scripts/update.sh [Version oder Zweig]
# Ohne Angabe wird der bereits ausgecheckte Stand installiert.
. "$(dirname "$0")/lib.sh"
need docker git gpg
[ -e .env ] || die "Keine Installation gefunden (.env fehlt)."
before=$(git rev-parse HEAD)
backup=$(sh scripts/backup.sh)
echo "Backup vor dem Update: $backup"

if [ $# -ge 1 ]; then
  [ -z "$(git status --porcelain --untracked-files=no)" ] || die "Es gibt lokale Aenderungen an Programmdateien."
  git fetch --tags origin "$1"
  git checkout --quiet --detach FETCH_HEAD
fi
# Seit 0.3.0 gehoert COMPOSE_FILE in .env, damit alle Skripte dieselben Dateien verwenden.
grep -q '^COMPOSE_FILE=' .env || {
  files=compose.yaml
  [ ! -e secrets/kerberos.keytab ] || files=compose.yaml:compose.kerberos.yaml
  echo "COMPOSE_FILE=$files" >>.env
}
echo "Installiere Version $(cat VERSION)."
if docker compose build && docker compose up -d --wait --wait-timeout 420 --remove-orphans; then
  echo "Update auf $(cat VERSION) abgeschlossen."
else
  echo "Update fehlgeschlagen. Zurueck zum vorherigen Stand:" >&2
  echo "  git checkout --detach $before" >&2
  echo "  docker compose build" >&2
  echo "  sh scripts/restore.sh $backup" >&2
  exit 1
fi
