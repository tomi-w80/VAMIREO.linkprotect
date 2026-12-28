# shellcheck shell=sh
# Gemeinsame Helfer; wird von den anderen Skripten eingebunden.
set -eu
cd "$(dirname "$0")/.."
umask 077

BACKUP_DIR=${BACKUP_DIR:-backups}
PASSPHRASE_FILE=${PASSPHRASE_FILE:-secrets/backup.pass}

die() { echo "Fehler: $*" >&2; exit 1; }
need() { for c in "$@"; do command -v "$c" >/dev/null 2>&1 || die "Programm fehlt: $c"; done; }
# Wert aus .env ohne die Datei auszufuehren
env_value() { sed -n "s/^$1=//p" "${2:-.env}" | tail -n 1; }

start_and_wait() {
  docker compose up -d --wait --wait-timeout 420 --remove-orphans ||
    die "Nicht alle Dienste sind bereit. Einzelheiten: docker compose ps und docker compose logs"
}
