#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
docker compose exec backend python -m app.cli bootstrap-admin "$@"
