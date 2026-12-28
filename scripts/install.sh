#!/bin/sh
# Erstinstallation: scripts/install.sh https://linkprotect.example.org [Port]
. "$(dirname "$0")/lib.sh"
umask 077 # Geheimnisse und Datenbankinhalte nur fuer den Eigentuemer
need docker python3 gpg
docker compose version >/dev/null 2>&1 || die "Docker Compose fehlt."

if [ ! -e .env ]; then
  [ $# -ge 1 ] || die "Bitte die HTTPS-Adresse angeben: scripts/install.sh https://linkprotect.example.org"
  case $1 in https://*) ;; *) die "Die Adresse muss mit https:// beginnen." ;; esac
  PUBLIC_URL=${1%/} HTTP_PORT=${2:-8490} python3 - <<'PY'
import base64, os, secrets
from pathlib import Path

values = {
    "PUBLIC_URL": os.environ["PUBLIC_URL"],
    "HTTP_PORT": os.environ["HTTP_PORT"],
    "POSTGRES_PASSWORD": secrets.token_hex(32),
    "GATEWAY_KEY": secrets.token_hex(32),
    "TOKEN_SIGNING_KEY": secrets.token_hex(32),
    "URL_ENCRYPTION_KEY": base64.urlsafe_b64encode(secrets.token_bytes(32)).decode(),
}
lines = []
for line in Path(".env.example").read_text().splitlines():
    key = line.split("=", 1)[0]
    lines.append(f"{key}={values[key]}" if key in values else line)
with open(".env", "x") as f:
    f.write("\n".join(lines) + "\n")
PY
  echo ".env mit neuen Geheimnissen angelegt."
fi

if [ ! -e "$PASSPHRASE_FILE" ]; then
  mkdir -p "$(dirname "$PASSPHRASE_FILE")"
  python3 -c 'import secrets; print(secrets.token_urlsafe(32))' >"$PASSPHRASE_FILE"
  echo "Kennwort fuer Backups angelegt: $PASSPHRASE_FILE"
  echo "WICHTIG: Bitte getrennt von diesem Server aufbewahren. Ohne es ist kein Backup lesbar."
fi

docker compose build
start_and_wait
echo "Lokales Administratorkonto:"
docker compose exec -T backend python -m app.cli bootstrap-admin ||
  echo "Es besteht bereits ein Administratorkonto."
echo "Fertig. Lokal erreichbar unter http://$(env_value HTTP_BIND):$(env_value HTTP_PORT)"
echo "Naechster Schritt: HTTPS-Proxy fuer $(env_value PUBLIC_URL) einrichten, siehe docs/INSTALLATION.md"
