# SwiftGrab README Rewrite — Design

## Goal

Replace the current skeleton `README.md` (tagline plus empty Introduction,
Features, Documentation, and How to Use sections) with a complete,
verified README that serves two audiences at once: self-hosters who want to
install and run the app, and contributors who want to understand the API and
architecture.

## Non-Goals

- No screenshots or GIFs — the repository contains no images.
- No changes to `docs/installation.rst`. It is inaccurate (references
  `venv/` and `python3 app/main.py`), so the README will not link to it.
  Fixing it is an optional follow-up, tracked below.
- No CI badges — `.github/workflows/` does not exist.
- No changes to application code, frontend code, or any file other than
  `README.md` (plus this spec).
- No restructure of `frontend/README.md` (it holds the Lovable-generated
  API prompt and stays as-is).

## Audience & Scope

Both audiences, single page. Decision recorded: Approach 1 — one
comprehensive README, not a thin README pointing at `docs/` pages.

Rationale: `docs/` is nearly empty and its only page is wrong; one accurate
README beats two divergent documents that drift apart.

## Section Outline (in order)

1. **Title, badges, intro** — tagline kept from the current README, followed
   by a 2-sentence generic description: self-hosted batch video/file
   downloader with HLS and yt-dlp support and a crawl-to-queue workflow.
   Badges are static shields only: CC0 license, Python 3.11, FastAPI, React.
2. **Features** — 8–10 bullets, each traceable to existing code: segmented
   parallel downloads, per-task pause/resume/stop, live speed/size/ETA,
   pre-flight size probe, concurrency limit with slot release on pause,
   DB-backed queue with crash recovery on restart, crawl-to-queue, runtime
   settings API, light/dark UI themes.
3. **Requirements** — Python 3.11+, PostgreSQL, Node.js 20+.
4. **Quick Start** — backend then frontend, numbered:
   1. `git clone` + `./setup.sh` (creates `env/`, installs `requirements/dev.txt`)
   2. create `.env` with the documented variables
   3. `createdb` + `alembic upgrade head`
   4. `PYTHONPATH=src uvicorn main:app --reload` from the repo root
   5. `cd frontend && npm install && npm run dev`
   6. open `http://localhost:5173`; API at `http://localhost:8000`, Swagger at `/docs`
5. **Usage → Using the Web UI** — walkthrough across all five real routes
   (`/` Dashboard, `/downloads` add/queue, `/tasks` list with search and
   pause/resume/stop, `/crawler` discover URLs, `/settings` runtime config):
   add a URL, watch progress, pause/resume, start a crawl, change settings.
6. **Usage → Using the API** — 6 copy-pasteable curl examples: add single,
   add bulk, list queue, pause/resume, start crawl, poll status.
7. **API Reference** — one table of all 15 endpoints: 14 under the `/api/v1`
   prefix (`config` 3, `crawler` 3, `downloader` 7, `video` 1) plus the root
   `GET /` health check, columns `METHOD | PATH | DESCRIPTION`. Source of
   truth: `src/routers/*.py`. Request/response schemas deferred to `/docs`.
8. **Supported Sites** — generic intro naming the adapter architecture, then
   the honest current list (the `milfnut` adapter), then the extension point:
   add a new adapter under `src/services/downloader/` and
   `src/services/crawler/`. Links to `.github/CONTRIBUTING.md`.
9. **Architecture** — short prose plus an annotated directory tree covering
   `src/` (routers → services → db/models) and `frontend/` (routes, lib/api),
   and the data flow: request → queue table → worker → status events → DB
   drain → polled by UI.
10. **Configuration** — table of every variable in `.env`
    (`DATABASE_URL`, `DOWNLOAD_DIR`, `ACTIVE_DOWNLOAD_LIMIT`,
    `PARALLEL_SEGMENTS`, `CRAWLER_MAX_PAGES`, `CRAWLER_MAX_URLS`,
    `REQUEST_TIMEOUT`, `USER_AGENT`) with defaults/purpose, plus a note that
    runtime overrides live in the DB and are edited via `GET/PUT/DELETE
    /api/v1/config` or the Settings page.
11. **Project Structure** — annotated tree of the repository root.
12. **Testing** — `pytest` invocation and what it covers
    (`src/tests/test_downloader.py`).
13. **Documentation** — links to `docs/`, `.github/CONTRIBUTING.md`,
    `.github/SECURITY.md`, `.github/SUPPORT.md`.
14. **Closing sections** — Support This Project, Community and Code of
    Conduct, Contributing, License (CC0), Contact — carried over verbatim
    from the existing README.

## Content Rules

- **Honesty rule:** every command in the README is executed by the
  implementer before it is written as an instruction. Commands that cannot
  be verified in the environment are described as pointers, never as tested
  steps.
- The stale `venv/` + `python3 app/main.py` flow is dropped in favour of the
  verified `env/` + `PYTHONPATH=src uvicorn main:app --reload`.
- Intro stays generic; only the "Supported Sites" section names adapters.
- No badge that can rot (no CI, no coverage, no version).
- Markdown style: standard GFM — headings, tables, fenced code blocks; no
  raw HTML, no images.

## Verification Plan

Run before finalizing, recording actual output:

1. `pytest` from the repo root (backend tests).
2. `alembic upgrade head` if PostgreSQL is reachable; otherwise describe the
   step without claiming it was run.
3. Boot the API (`PYTHONPATH=src uvicorn main:app --reload`) and `GET /`
   health check.
4. Execute every curl example against the live server and paste real
   responses or confirm the shape matches `src/schemas/`.
5. `npm run lint` and a `npm run dev` boot check in `frontend/`.
6. Verify each endpoint row in the API table against `src/routers/*.py`.

## Risks

- **PostgreSQL may not be running locally**, blocking steps 2–4. Mitigation:
  verify what is reachable, mark unverified steps explicitly rather than
  asserting them.
- **Site-specific naming**: the crawler targets one adult site. Mitigation:
  name the adapter factually in its own section, keep the intro generic.
- **Endpoint drift**: the table duplicates code. Mitigation: derive it
  directly from `src/routers/*.py` and note `/docs` as the schema source of
  truth.

## Optional Follow-Ups (out of scope)

- Fix or delete `docs/installation.rst` so it matches the verified flow.
- Add a screenshot of the dark-theme Downloads page once one exists.
