# SwiftGrab — GitHub-friendly & installable-first

2026-11-17 · small change (short design)

## Intent
Make the repo present well on GitHub and install reliably for a fresh user, treating the native install (`setup.sh` → `make dev`) as a first-class product surface, not an afterthought. Docker remains the recommended path; the native path must not rot silently.

## Goals
- CI that runs backend tests + frontend lint/typecheck/build on every PR and push to `dev`/`main`.
- CI that proves the native install works end-to-end (setup.sh → uvicorn boots → npm install → vite build).
- `setup.sh` hardened: idempotent, fails loudly, verifies Python 3.11+, gives actionable errors, supports `curl | bash` re-runs.
- README: CI badge, one-command native quick start matching reality.
- Housekeeping: ignore `*.db-wal`/`*.db-shm` and stray artifacts.

## Non-goals
- No Docker changes, no release/packaging pipeline (tarballs/homebrew), no versioning scheme — unless asked later.
- No app code changes.

## Approaches considered
1. **Lean CI only** (rejected per user choice): workflow + badge, no installer work.
2. **Installable-first (chosen)**: everything in 1 plus hardened `setup.sh`, an `install` CI job that runs the real setup and smoke-boots the API, README refresh.
3. **Full packaging** (rejected for now): releases with artifacts — out of scope.

## Chosen approach details
- `.github/workflows/ci.yml`, two jobs:
  - `backend`: setup Python 3.11, `pip install -r requirements/dev.txt`, run pytest (existing `src/tests`).
  - `frontend`: setup Node 20+, `npm ci`, `npm run lint`, `npm run build` (build also compiles tsc via vite + generates PWA).
  - `native-install`: on ubuntu-latest, run `./setup.sh` in a fresh checkout, create a minimal `.env`, boot `uvicorn` and curl a known endpoint (e.g. `/api/v1/config`), run `npm ci` + `npm run build` in `frontend/`.
- `setup.sh` rewrite (still ~30 lines): `set -euo pipefail`, Python version check (3.11+ via `python3 --version` parse), venv creation if missing, `pip install` always run, clear error messages, echo next steps (`make dev` / `.env` hint).
- README: add CI badge to the badge row; tighten "Quick Start (native)" step 1 to `./setup.sh && source env/bin/activate` (unchanged if already accurate).
- `.gitignore`: `swiftgrab.db-wal`, `swiftgrab.db-shm`, `*.pyc` sanity check, `.pytest_cache` (already there? verify).

## Left to the builder
- Exact curl endpoint choice for the smoke test (pick something stable in `src/routers/`).
- Whether frontend job needs its own cache tuning.
