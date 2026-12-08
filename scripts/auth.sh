#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
# Usuarios ficticios de laboratorio; no reutilizar estas claves.
if [[ -f .env ]]; then
  set -a; source .env; set +a
fi
export DEMO_PASSWORD_MARTIN="${DEMO_PASSWORD_MARTIN:-Demo-martin-2026!}"
export DEMO_PASSWORD_KEVIN="${DEMO_PASSWORD_KEVIN:-Demo-kevin-2026!}"
export DEMO_PASSWORD_FELIPE="${DEMO_PASSWORD_FELIPE:-Demo-felipe-2026!}"
export DEMO_PASSWORD_ADMIN="${DEMO_PASSWORD_ADMIN:-Demo-admin-2026!}"
PYTHON=python3
if [[ -x .venv/bin/python ]]; then PYTHON=.venv/bin/python; fi
AUTH_LISTEN_HOST=${AUTH_LISTEN_HOST:-0.0.0.0}
AUTH_LISTEN_PORT=${AUTH_LISTEN_PORT:-9443}
AUTH_TLS_CERT=${AUTH_TLS_CERT:-runtime/tls/server.crt}
AUTH_TLS_KEY=${AUTH_TLS_KEY:-runtime/tls/server.key}
if [[ ! -f "$AUTH_TLS_CERT" || ! -f "$AUTH_TLS_KEY" ]]; then
  echo 'Falta certificado: bash scripts/cert.sh 127.0.0.1' >&2; exit 1
fi
exec "$PYTHON" -m uvicorn main:app --app-dir auth-demo --host "$AUTH_LISTEN_HOST" --port "$AUTH_LISTEN_PORT" --ssl-certfile "$AUTH_TLS_CERT" --ssl-keyfile "$AUTH_TLS_KEY" --no-access-log
