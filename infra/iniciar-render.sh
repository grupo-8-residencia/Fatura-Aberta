#!/usr/bin/env bash
set -euo pipefail

export FA_URL_PUBLICA="${FA_URL_PUBLICA:-${RENDER_EXTERNAL_URL:-}}"
uvicorn fa_api.main:app --host 127.0.0.1 --port 8000 --no-access-log &
api=$!
HOSTNAME=0.0.0.0 PORT="${PORT:-10000}" node /app/web/server.js &
web=$!

trap 'kill -TERM "$api" "$web" 2>/dev/null || true' EXIT
trap 'exit 0' TERM INT
wait -n "$api" "$web"
