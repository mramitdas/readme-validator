# GitHub-Friendly & Installable-First Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add CI (tests + build + a real native-install smoke test), harden `setup.sh`, and refresh the README so the native install path is a first-class, verified surface.

**Architecture:** One GitHub Actions workflow with three independent jobs (backend, frontend, native-install). `setup.sh` becomes an idempotent, version-checked installer that CI exercises from a fresh checkout. No app code changes.

**Tech Stack:** GitHub Actions (ubuntu-latest), Python 3.11 + pytest, Node 20 + npm/vite, bash.

**Spec:** `docs/superpowers/specs/2026-11-17-github-friendly-installable-design.md`

## Global Constraints

- Python floor: 3.11 (README states 3.11+)
- Node: 20+ for frontend
- CI triggers: push + pull_request on `main` and `dev`
- No application code changes
- `setup.sh` must remain safe to re-run (idempotent) and work when piped from curl (no interactive prompts)

## Review Focus

- `setup.sh` run in a repo with an existing populated `env/` — must not delete or break it, must still finish cleanly (pinned by Task 2 rerun test)
- Python < 3.11 — script must exit non-zero with a clear message, not fail mid-venv (pinned by Task 2 version-check test)
- Missing dev deps — `requirements/dev.txt` must include everything `pytest src/tests` imports (pytest-asyncio, httpx) so CI's backend job is a true mirror of local dev (pinned by Task 1 backend job run)
- Fresh-checkout native install — uvicorn must boot and serve `/api/v1/config` 200 without any `.env` (app has defaults; verify, don't assume) (pinned by Task 3 native-install job)
- `frontend` build on clean CI cache — `npm ci` + `npm run build` must succeed including PWA service-worker generation (pinned by Task 3 frontend job)

---

### Task 1: Fix dev requirements + verify backend tests run from cold env

**Files:**
- Modify: `requirements/dev.txt`
- Test: `src/tests` (existing suite)

**Interfaces:**
- Consumes: nothing
- Produces: `requirements/dev.txt` that `pip install -r requirements/dev.txt` makes `PYTHONPATH=src python -m pytest src/tests` pass with zero collection errors. CI Task 3 depends on this file.

- [ ] **Step 1: Reproduce the cold-env failure**

Run: `python3 -m venv /tmp/coldenv && /tmp/coldenv/bin/pip install -r requirements/dev.txt && PYTHONPATH=src /tmp/coldenv/bin/python -m pytest src/tests -q`
Expected: collection error (`ModuleNotFoundError: pytest_asyncio` or `httpx`)

- [ ] **Step 2: Add the missing test deps to `requirements/dev.txt`**

Append (pinned loosely, matching repo style of unpinned deps):
```
pytest-asyncio
httpx
```

- [ ] **Step 3: Re-run the cold-env check**

Run: `/tmp/coldenv/bin/pip install -r requirements/dev.txt && PYTHONPATH=src /tmp/coldenv/bin/python -m pytest src/tests -q`
Expected: `31 passed` (or the current suite count with no errors)

- [ ] **Step 4: Commit**

```bash
git add requirements/dev.txt
git commit -m "fix: add missing test deps to requirements/dev.txt"
```

### Task 2: Harden setup.sh

**Files:**
- Modify: `setup.sh`
- Test: manual runs (script has no framework; verify via bash)

**Interfaces:**
- Consumes: `requirements/dev.txt` (from Task 1)
- Produces: `./setup.sh` — exit 0, creates `env/` venv with dev deps installed, idempotent, Python 3.11+ gate. CI native-install job (Task 3) depends on this behavior.

- [ ] **Step 1: Write the new setup.sh**

```bash
#!/usr/bin/env bash
# SwiftGrab native installer: creates ./env and installs dev dependencies.
# Safe to re-run; works when piped (curl ... | bash).
set -euo pipefail
cd "$(dirname "$0")"   # run from repo root even when piped

PY=python3
if ! command -v "$PY" >/dev/null 2>&1; then
  echo "error: python3 not found. Install Python 3.11+ first: https://www.python.org/downloads/" >&2
  exit 1
fi

if ! "$PY" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)'; then
  echo "error: SwiftGrab needs Python 3.11+, found $($PY --version 2>&1)." >&2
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
```

- [ ] **Step 2: Verify fresh install**

Run: `rm -rf env && ./setup.sh && echo OK`
Expected: `OK` with the three "Next steps" lines

- [ ] **Step 3: Verify idempotency**

Run: `./setup.sh && echo OK`
Expected: `OK`, existing `env/` untouched

- [ ] **Step 4: Verify Python gate**

Run: `PYTHONDONTWRITEBYTECODE=1 bash -c 'PATH=/tmp/fakebin:$PATH ./setup.sh'` where /tmp/fakebin holds a `python3` shim reporting 3.10
Expected: exits non-zero with the "needs Python 3.11+" message

- [ ] **Step 5: Run backend tests with the freshly built env**

Run: `PYTHONPATH=src ./env/bin/python -m pytest src/tests -q`
Expected: all pass

- [ ] **Step 6: Commit**

```bash
git add setup.sh
git commit -m "feat: harden setup.sh (version gate, idempotent, curl-safe)"
```

### Task 3: CI workflow + gitignore housekeeping + README badge

**Files:**
- Create: `.github/workflows/ci.yml`
- Modify: `.gitignore` (add `swiftgrab.db-wal`, `swiftgrab.db-shm`)
- Modify: `README.md` (badge row: add CI badge after the License badge)

**Interfaces:**
- Consumes: hardened `setup.sh` (Task 2), fixed `requirements/dev.txt` (Task 1)
- Produces: `.github/workflows/ci.yml` with jobs `backend`, `frontend`, `native-install`

- [ ] **Step 1: Write `.github/workflows/ci.yml`**

```yaml
name: CI

on:
  push:
    branches: [main, dev]
  pull_request:
    branches: [main, dev]

jobs:
  backend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
          cache: pip
      - run: pip install -r requirements/dev.txt
      - run: PYTHONPATH=src python -m pytest src/tests -q

  frontend:
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: frontend
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: 20
          cache: npm
          cache-dependency-path: frontend/package-lock.json
      - run: npm ci
      - run: npm run lint
      - run: npm run build

  native-install:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
      - uses: actions/setup-node@v4
        with:
          node-version: 20
      - name: Run installer
        run: ./setup.sh
      - name: Smoke-boot API and hit an endpoint
        run: |
          set -euo pipefail
          ./env/bin/uvicorn main:app --host 127.0.0.1 --port 8123 &
          for i in $(seq 1 30); do
            curl -fsS http://127.0.0.1:8123/api/v1/config >/dev/null 2>&1 && break
            sleep 1
            [ "$i" = 30 ] && { echo "API did not come up"; exit 1; }
          done
          curl -fsS http://127.0.0.1:8123/api/v1/config | head -c 200
      - name: Build frontend
        run: |
          cd frontend
          npm ci
          npm run build
```

Note: confirm `/api/v1/config` answers GET without a `.env` locally before committing (it reads DB default state; the app creates sqlite by default per README config).

- [ ] **Step 2: Verify the smoke-boot sequence locally (mirrors the CI job)**

Run: `./env/bin/uvicorn main:app --host 127.0.0.1 --port 8124 &` then `curl -fsS http://127.0.0.1:8124/api/v1/config -o /dev/null -w "%{http_code}"`
Expected: `200` (if it isn't, pick `/api/v1/downloader/queue` — verified 200 in this session — and adjust the workflow before committing)

- [ ] **Step 3: Add to `.gitignore`**

Under the existing `swiftgrab.db` line (line ~236):
```
swiftgrab.db-wal
swiftgrab.db-shm
```

- [ ] **Step 4: README badge row**

After the License badge line (README.md line 3), add:
```markdown
[![CI](https://github.com/OWNER/REPO/actions/workflows/ci.yml/badge.svg)](https://github.com/OWNER/REPO/actions/workflows/ci.yml)
```
Use the actual GitHub owner/repo from `git remote get-url origin` if a remote exists; otherwise use a `SWIFTGRAB_OWNER/SwiftGrab` placeholder and leave a note in the commit message that the owner must be filled in on first push.

- [ ] **Step 5: Commit**

```bash
git add .github/workflows/ci.yml .gitignore README.md docs/superpowers
git commit -m "ci: add backend/frontend/native-install workflows + installable-first housekeeping"
```

### Task 4: Full local verification

**Files:** none (verification only)

- [ ] **Step 1: Fresh full install from scratch**

Run: `rm -rf env && ./setup.sh && PYTHONPATH=src ./env/bin/python -m pytest src/tests -q`
Expected: install completes, all tests pass

- [ ] **Step 2: Frontend lint + build from clean state**

Run: `cd frontend && npm run lint && npm run build`
Expected: both exit 0

- [ ] **Step 3: Committed state clean**

Run: `git status --short`
Expected: empty (or only ignored artifacts like `swiftgrab.db-wal` once gitignored)
