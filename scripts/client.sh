#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
if [[ ! -f .env ]]; then echo "Falta .env: cp .env.example .env" >&2; exit 1; fi
cd app-go
set -a
source ../.env
set +a
exec go run ./cmd/mail-client
