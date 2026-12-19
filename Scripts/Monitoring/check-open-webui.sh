#!/usr/bin/env bash

set -u

HEALTH_URL="http://127.0.0.1:3000/health"

if curl --silent --fail --max-time 5 "$HEALTH_URL" >/dev/null; then
    printf '%s\n' "Open WebUI: disponible"
else
    printf '%s\n' "Open WebUI: no responde" >&2
    exit 1
fi
