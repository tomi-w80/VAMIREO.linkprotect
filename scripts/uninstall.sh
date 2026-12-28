#!/bin/sh
# Deinstallation: scripts/uninstall.sh            entfernt Container, Netze und Images, behaelt alle Daten
#                 scripts/uninstall.sh --daten    loescht zusaetzlich die Datenbank unwiderruflich
. "$(dirname "$0")/lib.sh"
need docker
[ -e .env ] || die "Keine Installation gefunden (.env fehlt)."
project=$(env_value COMPOSE_PROJECT_NAME)
if [ "${1:-}" = "--daten" ]; then
  echo "Alle Links, Freigaben, Regeln, Benutzer und Protokolle von $project werden geloescht."
  echo "Geschuetzte Links in bereits zugestellten E-Mails funktionieren danach dauerhaft nicht mehr."
  printf 'Zum Fortfahren den Projektnamen %s eingeben: ' "$project"
  read -r answer
  [ "$answer" = "$project" ] || die "Abgebrochen."
  docker compose down --volumes --rmi local --remove-orphans
else
  docker compose down --rmi local --remove-orphans
  echo "Die Daten sind erhalten. scripts/install.sh nimmt den Betrieb wieder auf."
fi
echo "Nicht entfernt: .env, secrets/ und $BACKUP_DIR/. Bitte vorher die PMG-Anbindung deaktivieren, siehe docs/INSTALLATION.md."
