#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
# Usuarios ficticios de laboratorio; no reutilizar estas claves.
export DEMO_PASSWORD_MARTIN='Demo-martin-2026!' DEMO_PASSWORD_KEVIN='Demo-kevin-2026!' DEMO_PASSWORD_FELIPE='Demo-felipe-2026!' DEMO_PASSWORD_ADMIN='Demo-admin-2026!'
exec python3 -m uvicorn main:app --app-dir auth-demo --host 0.0.0.0 --port 9443 --ssl-certfile runtime/tls/server.crt --ssl-keyfile runtime/tls/server.key --no-access-log
