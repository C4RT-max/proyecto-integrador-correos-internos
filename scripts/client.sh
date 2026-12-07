#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
cd app-go
set -a
source ../.env
set +a
exec go run ./cmd/mail-client
