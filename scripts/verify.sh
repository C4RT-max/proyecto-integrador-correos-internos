#!/usr/bin/env bash
# Regresión completa: las simulaciones solo prueban la instrumentación.
set -eu
cd "$(dirname "$0")/.."
ROOT="$PWD"
OUT="${EVIDENCE_ROOT:-$ROOT/docs/evidencias/verificacion-$(date +%Y%m%d-%H%M%S)}"
mkdir -p "$OUT" runtime/go-cache
export GOCACHE="$ROOT/runtime/go-cache"
run() { name="$1"; shift; printf 'Verificando %s\n' "$name"; "$@" > "$OUT/$name.txt" 2>&1; }
run build bash -c 'cd app-go && go build ./...'
run vet bash -c 'cd app-go && go vet ./...'
run go-test bash -c 'cd app-go && go test -count=1 -v ./...'
run race bash -c 'cd app-go && go test -race -count=1 ./...'
run auth .venv/bin/python scripts/test_auth.py
EVIDENCE_DIR="$OUT/integracion" run integracion .venv/bin/python scripts/integration.py
EVIDENCE_DIR="$OUT/http" run http .venv/bin/python scripts/test_gui_http.py
EVIDENCE_DIR="$OUT/navegador" run navegador .venv/bin/python scripts/test_gui.py
EVALUATION_EVIDENCE_DIR="$OUT/simulacion" run evaluacion .venv/bin/python scripts/test_evaluation.py
EVALUATION_EVIDENCE_DIR="$OUT/simulacion" run evaluacion-navegador .venv/bin/python scripts/test_evaluation_browser.py
printf 'Regresión completa aprobada. Evidencias: %s\n' "$OUT"
