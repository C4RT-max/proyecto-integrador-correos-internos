#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
ip=${1:?Uso: bash scripts/cert.sh IP_DEL_SERVIDOR}
python3 -c 'import ipaddress,sys; ipaddress.IPv4Address(sys.argv[1])' "$ip" || { echo 'Use una IPv4 válida' >&2; exit 1; }
mkdir -p runtime/tls
chmod 700 runtime runtime/tls
umask 077
cfg=$(mktemp)
trap 'rm -f "$cfg"' EXIT
cat > "$cfg" <<CONF
[req]
distinguished_name=dn
x509_extensions=ext
prompt=no
[dn]
CN=correo-lab
[ext]
subjectAltName=IP:$ip,IP:127.0.0.1,DNS:localhost
CONF
openssl req -x509 -newkey rsa:2048 -sha256 -nodes -days 30 -config "$cfg" -keyout runtime/tls/server.key -out runtime/tls/server.crt
