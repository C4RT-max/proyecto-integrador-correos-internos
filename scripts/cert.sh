#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
ip=${1:?Uso: bash scripts/cert.sh IP_DEL_SERVIDOR}
mkdir -p runtime/tls
chmod 700 runtime runtime/tls
umask 077
openssl req -x509 -newkey rsa:2048 -sha256 -nodes -days 30 -subj '/CN=correo-lab' -addext "subjectAltName=IP:$ip,IP:127.0.0.1,DNS:localhost" -keyout runtime/tls/server.key -out runtime/tls/server.crt
