#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/../.."
bash scripts/setup.sh
if ! grep -q '^GUI_TLS_CERT=' .env; then
  cat >> .env <<'ENV'

# Seguridad: HTTPS también entre navegador y cliente local.
GUI_TLS_CERT=../runtime/tls/server.crt
GUI_TLS_KEY=../runtime/tls/server.key
ENV
fi
printf 'Acceso de Seguridad: https://127.0.0.1:8080. Instale el certificado público de laboratorio en el almacén de confianza; no ignore errores de certificado.\n'
