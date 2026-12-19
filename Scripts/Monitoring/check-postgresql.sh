#!/usr/bin/env bash

set -u

CONTAINER="sineos-postgres"

if podman exec "$CONTAINER" pg_isready -U sineos -d sineos >/dev/null 2>&1; then
    printf '%s\n' "PostgreSQL: disponible"
else
    printf '%s\n' "PostgreSQL: no responde" >&2
    exit 1
fi
