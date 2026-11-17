#!/usr/bin/env bash
# SwiftGrab native installer: creates ./env and installs dev dependencies.
# Safe to re-run; works when piped from curl (no interactive prompts).
set -euo pipefail
cd "$(dirname "$0")"   # run from repo root even when piped

PY=python3
if ! command -v "$PY" >/dev/null 2>&1; then
  echo "error: python3 not found. Install Python 3.11+ first: https://www.python.org/downloads/" >&2
  exit 1
fi

if ! "$PY" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)'; then
  echo "error: SwiftGrab needs Python 3.11+, found $($PY --version 2>&1). Install it from https://www.python.org/downloads/" >&2
  exit 1
fi

echo "==> Creating virtualenv at ./env (kept if it already exists)"
[ -d env ] || "$PY" -m venv env

echo "==> Installing dependencies (requirements/dev.txt)"
./env/bin/python -m pip install --quiet --upgrade pip
./env/bin/python -m pip install --quiet -r requirements/dev.txt

echo
echo "Done. Next steps:"
echo "  1. Create a .env (see README 'Quick Start (native)')"
echo "  2. make dev   # runs backend + frontend together"
echo "  or manually:  source env/bin/activate"
