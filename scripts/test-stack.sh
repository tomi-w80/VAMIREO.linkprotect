#!/bin/sh
# Prueft Installation, Gateway, Backup und Wiederherstellung mit echten Containern (fuer die CI).
# Nur in einem Wegwerf-Arbeitsverzeichnis ausfuehren: legt eine Installation an und loescht sie wieder.
. "$(dirname "$0")/lib.sh"
[ ! -e .env ] || die "Hier besteht bereits eine Installation (.env)."
export COMPOSE_PROJECT_NAME=linkprotect-stacktest
base=http://127.0.0.1:18499
sh scripts/install.sh https://linkprotect.example.org 18499 >/dev/null
sed -i "s/^COMPOSE_PROJECT_NAME=.*/COMPOSE_PROJECT_NAME=$COMPOSE_PROJECT_NAME/" .env

rows() { docker compose exec -T db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -tAc "select count(*), md5(string_agg(id || ciphertext::text, chr(44) order by id)) from links"'; }
expect() { [ "$2" = "$3" ] || die "$1: erwartet $2, erhalten $3"; echo "ok: $1"; }
code() { curl -s -o /dev/null -w '%{http_code}' "$@"; }

expect "Portal" 200 "$(code $base/link)"
expect "Anwendung" 200 "$(code $base/app/sys/benutzer)"
expect "Service Worker" 200 "$(code $base/app/sw.js)"
expect "Fachdaten nur nach Anmeldung" 401 "$(code $base/api/work/links)"
expect "Gateway ohne Schluessel" 401 "$(code -H 'Content-Type: application/json' -d '{"url":"https://example.com/"}' $base/api/gateway/register)"
expect "Gateway mit Schluessel" 201 "$(code -H "Authorization: Bearer $(env_value GATEWAY_KEY)" \
  -H 'Content-Type: application/json' -d '{"url":"https://example.com/"}' $base/api/gateway/register)"

before=$(rows)
file=$(sh scripts/backup.sh)
docker compose exec -T db sh -c 'psql -q -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "delete from links"'
[ "$(rows)" != "$before" ] || die "Testdaten wurden nicht entfernt."
sh scripts/restore.sh "$file" --yes
expect "Daten nach Wiederherstellung" "$before" "$(rows)"
expect "Anwendung nach Wiederherstellung" 200 "$(code $base/api/health)"
printf '%s\n' "$COMPOSE_PROJECT_NAME" | sh scripts/uninstall.sh --daten >/dev/null
echo "Stack-Test bestanden."
