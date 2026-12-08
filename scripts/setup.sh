#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
for cmd in go python3 openssl; do
  command -v "$cmd" >/dev/null || { echo "Falta instalar $cmd" >&2; exit 1; }
done
python3 -m venv .venv
.venv/bin/python -m pip install -r auth-demo/requirements.txt
[[ -f .env ]] || cp .env.example .env
if [[ ! -f runtime/tls/server.crt && ! -f runtime/tls/server.key ]]; then
  bash scripts/cert.sh "${1:-127.0.0.1}"
elif [[ ! -f runtime/tls/server.crt || ! -f runtime/tls/server.key ]]; then
  echo 'Certificado incompleto. Revise runtime/tls antes de regenerar.' >&2; exit 1
fi
printf '\nPreparado. Abra tres terminales en esta carpeta:\n  bash scripts/auth.sh\n  bash scripts/server.sh\n  bash scripts/client.sh\n'
