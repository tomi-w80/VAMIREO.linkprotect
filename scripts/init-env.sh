#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
if [ -e .env ]; then echo ".env existiert bereits; keine Aenderung." >&2; exit 1; fi
umask 077
python3 - <<'PY'
import os, secrets, base64
from pathlib import Path
src = Path(".env.example").read_text()
values = {"POSTGRES_PASSWORD":secrets.token_hex(32), "GATEWAY_KEY":secrets.token_hex(32),
          "TOKEN_SIGNING_KEY":secrets.token_hex(32), "URL_ENCRYPTION_KEY":base64.urlsafe_b64encode(secrets.token_bytes(32)).decode()}
with open(".env","x") as f:
    f.write("\n".join(line.split("=",1)[0]+"="+values[line.split("=",1)[0]] if line.split("=",1)[0] in values else line for line in src.splitlines())+"\n")
print(".env erstellt. PUBLIC_URL und Port anpassen. Geheimnisse sicher verwahren.")
PY
