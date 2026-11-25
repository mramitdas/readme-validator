# SwiftGrab

[![License: CC0](https://img.shields.io/badge/license-CC0_1.0-lightgrey)](https://creativecommons.org/publicdomain/zero/1.0/)
[![CI](https://github.com/mramitdas/SwiftGrab/actions/workflows/ci.yml/badge.svg)](https://github.com/mramitdas/SwiftGrab/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.11-blue)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)](https://react.dev/)

**SwiftGrab: The lightning-fast downloader that snatches files from the web in a flash, turning endless waits into instant wins. Perfect for binge-downloading videos, docs, or datasets without the buffer blues—grab, save, and scroll on!**

SwiftGrab is a self-hosted batch downloader: you hand it URLs (one at a time, in bulk, or by crawling a site), and it queues, downloads, and tracks them in parallel with live progress. It ships with a FastAPI backend, a SQLite-backed job queue, and an installable React web app (PWA) for watching and controlling everything from your browser.

## Features

- **Installable web app (PWA)** — install it from the browser ("Add to Home Screen") and it runs as a standalone app, no browser chrome.
- **Offline viewing** — the app shell and your completed downloads stay viewable with no network connection.
- **Parallel segmented downloads** — files are fetched in configurable segments (`PARALLEL_SEGMENTS`) for maximum throughput, including HLS streams.
- **Per-task controls** — pause, resume, or stop any individual download without disturbing the rest of the queue.
- **Live progress** — per-task speed, downloaded bytes, total size, ETA, and phase, polled straight from the queue API.
- **Download-complete notifications** — the browser tells you when a download finishes, even if the tab is in the background.
- **Pre-flight size probe** — samples the stream's segments up front so the UI can show a total size and ETA while downloading.
- **Integrity checks** — segments are retried on failure and every one must arrive intact; if the merged file comes out far smaller than measured, the task is marked `failed` instead of silently saving a truncated video.
- **Concurrency limit** — at most `ACTIVE_DOWNLOAD_LIMIT` downloads run at once; paused tasks release their slot immediately, and total sockets are capped by `MAX_CONCURRENT_CONNECTIONS`.
- **Durable queue** — downloads are persisted in SQLite; anything still `Pending` when the server restarts is automatically re-enqueued on boot.
- **Crawl-to-queue** — point the crawler at a listing or search page, and every URL it discovers is handed straight to the download queue.
- **Runtime configuration** — change settings from the Settings page or the `/api/v1/config` API; no server restart required for most keys.
- **Light and dark themes** — the UI ships both, with a preference persisted in the browser.

## Requirements

### With Docker (recommended)

- Docker 24+ and Docker Compose v2

### Without Docker

- Python 3.11+
- Node.js 20+ and npm
- FFmpeg (used to remux downloaded segments into the final file)

## Quick Start (Docker)

```bash
git clone <this-repository-url>
cd SwiftGrab

make up
```

That builds both images and starts the stack. Open **http://localhost:8080**.

To install it as a standalone app, open that URL in Chrome/Edge and choose **Install SwiftGrab** from the address bar (or *Add to Home Screen* on mobile/Safari). It then launches in its own window and keeps working offline.

| Command | What it does |
| --- | --- |
| `make up` | Build and start everything |
| `make down` | Stop everything |
| `make restart` | Restart everything |
| `make logs` | Follow container logs |
| `make status` | Show container status |
| `make clean` | Stop, remove volumes and images |
| `make docker-native` | UI in Docker + native backend, so Browse opens the OS folder picker (`:8081`) |
| `make docker-native-down` | Stop that UI and its host backend |

The SQLite database and all downloaded media live in the `swiftgrab-data` Docker volume, so they survive rebuilds and restarts. Downloaded files land in `/app/data/downloads` inside the container.

### Native folder picker in Docker

A container has no GUI, so **Browse** shows the in-app folder navigator (it lists `/app/data`). To pick folders with the real OS dialog, `make docker-native` serves the same UI from a container while running the API natively on your machine: open **http://127.0.0.1:8081**. In this mode the database (`~/swiftgrab.db`) and downloads are host-side, not in the Docker volume. Stop it with `make docker-native-down`.

## Quick Start (native)

> Shortcut: after `./setup.sh` and a `.env`, `make dev` opens the API and UI in two terminal tabs (iTerm2 or Terminal.app), installs missing Node deps, and picks free ports. Use `TERM_APP=print make dev` to print the commands instead.

### 1. Backend

```bash
git clone <this-repository-url>
cd SwiftGrab

# Create the virtualenv (env/) and install dependencies
./setup.sh
source env/bin/activate
```

### 2. Environment file

Create a `.env` in the repository root (it is gitignored):

```bash
DATABASE_URL=sqlite+aiosqlite:///./swiftgrab.db
DOWNLOAD_DIR=$HOME/Downloads/SwiftGrab
ACTIVE_DOWNLOAD_LIMIT=8
PARALLEL_SEGMENTS=32
MAX_CONCURRENT_CONNECTIONS=64
CRAWLER_MAX_PAGES=10
CRAWLER_MAX_URLS=100
REQUEST_TIMEOUT=15
USER_AGENT="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
```

Every variable is described in [Configuration](#configuration).


### 3. Run the API

```bash
PYTHONPATH=src uvicorn main:app --reload
```

Run this from the repository root. The API listens on `http://localhost:8000`, with interactive Swagger docs at `http://localhost:8000/docs`.

> The `PYTHONPATH=src` prefix is required — the app modules live under `src/` while the entrypoint imports them as `src.*`.

### 4. Run the web UI

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:8080**. The UI talks to `http://localhost:8000` by default (override with `VITE_API_BASE_URL`, or from the Settings page at runtime).

## How to Use

### Using the Web UI

| Page | What it does |
|------|--------------|
| `/` (Dashboard) | Live overview of the queue plus shortcuts to add downloads, crawl a site, and view tasks. |
| `/downloads` | Queue one URL or a batch of URLs for download. |
| `/tasks` | The full queue: search, filter, watch progress/speed/ETA, and pause, resume, or stop individual items. |
| `/crawler` | Discover video URLs from a listing or search page, then hand them to the queue. |
| `/settings` | Edit runtime settings (download directory, concurrency, crawler limits), reset keys to default, point the UI at a different API base, switch theme. |

A typical session:

1. Open **Downloads**, paste a URL, and submit — it appears in the queue as `queued`.
2. Open **Tasks** to watch it move to `downloading`, with live speed, bytes, and ETA. Pause it to free a concurrency slot, resume when you're ready.
3. Open **Crawler**, enter a listing URL plus page/URL limits, and start the crawl — discovered URLs flow into the queue automatically.
4. Adjust **Settings** at any time; most changes apply without a restart.

### Using the API

All endpoints below are prefixed with `http://localhost:8000`.

```bash
# Health check
curl http://localhost:8000/

# Queue a single URL (use a URL from a supported site)
curl -X POST http://localhost:8000/api/v1/downloader/add \
  -H 'Content-Type: application/json' \
  -d '{"url": "https://example.com/video-page/"}'

# Queue many URLs at once
curl -X POST http://localhost:8000/api/v1/downloader/add-bulk \
  -H 'Content-Type: application/json' \
  -d '{"urls": ["https://example.com/a/", "https://example.com/b/"]}'

# Snapshot the whole queue (queued / active / completed / failed / stopped)
curl http://localhost:8000/api/v1/downloader/queue

# Pause, resume, or stop a specific download
curl -X POST http://localhost:8000/api/v1/downloader/<download_id>/pause
curl -X POST http://localhost:8000/api/v1/downloader/<download_id>/resume
curl -X POST http://localhost:8000/api/v1/downloader/<download_id>/stop

# Poll a single download
curl http://localhost:8000/api/v1/downloader/status/<download_id>

# Start a crawl from a search/listing page
curl -X POST http://localhost:8000/api/v1/crawler/milfnut/url \
  -H 'Content-Type: application/json' \
  -d '{"url": "https://example.com/?s=query", "max_pages": 10, "max_urls": 100}'

# Check crawl progress (job_id comes from the crawl response)
curl http://localhost:8000/api/v1/crawler/<job_id>
```

## API Reference

Every route is served under the `/api/v1` prefix, except the root health check. Request and response schemas are documented interactively at [`/docs`](http://localhost:8000/docs).

| Method | Path | Description |
|--------|------|-------------|
| GET | `/` | Health check: status, uptime, memory, CPU, database |
| GET | `/api/v1/config` | Read all runtime settings |
| PUT | `/api/v1/config` | Update runtime settings |
| DELETE | `/api/v1/config/{key}` | Reset one setting to its default |
| POST | `/api/v1/crawler/milfnut` | Start a keyword-targeted crawl |
| POST | `/api/v1/crawler/milfnut/url` | Start a crawl from a listing/search URL |
| GET | `/api/v1/crawler/{job_id}` | Status of a crawl job |
| POST | `/api/v1/downloader/add` | Queue a single URL |
| POST | `/api/v1/downloader/add-bulk` | Queue multiple URLs |
| GET | `/api/v1/downloader/queue` | Full queue snapshot with `active_limit` |
| GET | `/api/v1/downloader/status/{download_id}` | Status of one download |
| POST | `/api/v1/downloader/{download_id}/pause` | Pause a download |
| POST | `/api/v1/downloader/{download_id}/resume` | Resume a download |
| POST | `/api/v1/downloader/{download_id}/stop` | Stop a download |
| POST | `/api/v1/video/add` | Add URLs to the site table (deduped, existing skipped) |

## Supported Sites

SwiftGrab separates "what to download" from "how to download it". A site adapter knows how to turn a page URL into a real media URL and how to crawl a listing page for more.

- **Adapters live in** `src/services/downloader/` (fetch + assembly) and `src/services/crawler/` (discovery).
- **Currently included:** the `milfnut` adapter, which backs the `/api/v1/crawler/milfnut*` endpoints and the default `table_name` on the download endpoints.
- **Adding a site:** implement a downloader/crawler module for it, expose it through a router in `src/routers/`, and add its table to `src/schemas/`. See the [Contribution Guidelines](.github/CONTRIBUTING.md).

To download other sites today, you can still pass their URLs directly to `/api/v1/downloader/add` if they resolve to a directly fetchable media file.

## Architecture

```
Request (UI or curl)
        │
        ▼
FastAPI routers ──── src/routers/       config · crawler · downloader · video
        │
        ▼
Services ─────────── src/services/      downloader: segment/HLS fetch + worker
                                        crawler: discovery → queue handoff
                                        settings: runtime config, DB overrides
        │
        ▼
SQLite ───────────── src/db/, src/models/   queue rows · downloads table · settings
        │                ▲
        │                └── status events drained to the DB by a background task
        ▼
GET /api/v1/downloader/queue  ── polled by the frontend
```

- **Startup:** settings are loaded into memory (DB values layered over env defaults), then any download still `Pending` is re-enqueued.
- **Workers:** honor `ACTIVE_DOWNLOAD_LIMIT`, spawning `PARALLEL_SEGMENTS` segment tasks per file, trimmed further so total sockets stay under `MAX_CONCURRENT_CONNECTIONS`.
- **Shutdown:** the status-drain task is cancelled and the engine disposed cleanly.

The frontend is a TanStack Start/React 19 app (`frontend/`) using TanStack Router for the pages above and React Query for polling the queue.

## Configuration

Set these in `.env` at the repository root. Values are read at startup; most can be overridden later at runtime via **Settings** or `PUT /api/v1/config`.

| Variable | Example | Purpose |
|----------|---------|---------|
| `DATABASE_URL` | `sqlite+aiosqlite:///./swiftgrab.db` | SQLite connection string via aiosqlite |
| `DOWNLOAD_DIR` | `$HOME/Downloads/SwiftGrab` | Directory where completed files are written |
| `ACTIVE_DOWNLOAD_LIMIT` | `8` | Maximum downloads running concurrently |
| `PARALLEL_SEGMENTS` | `32` | Parallel segments per download |
| `MAX_CONCURRENT_CONNECTIONS` | `64` | Global socket cap; segment workers per download shrink to stay under it |
| `CRAWLER_MAX_PAGES` | `10` | Page ceiling for a crawl job |
| `CRAWLER_MAX_URLS` | `100` | URL ceiling for a crawl job |
| `REQUEST_TIMEOUT` | `15` | Outbound HTTP timeout, in seconds |
| `USER_AGENT` | `Mozilla/5.0 …` | User-Agent sent with outbound requests |

Settings marked `requires_restart` in `GET /api/v1/config` need a server restart; the rest apply immediately. `DELETE /api/v1/config/{key}` restores a single key to its environment default.

## Project Structure

```
SwiftGrab/
├── docker/
│   └── nginx.conf           # serves the PWA and proxies /api to the backend
├── docs/                    # Sphinx-style docs
├── frontend/                # React 19 + TanStack Start UI (PWA)
│   ├── public/icons/        # PWA icons (72 → 512, maskable)
│   ├── scripts/build-sw.mjs # regenerates sw.js after the SPA prerender
│   └── src/routes/          # dashboard, downloads, tasks, crawler, settings
├── requirements/             # base.txt, dev.txt, prod.txt
├── src/
│   ├── main.py              # FastAPI entrypoint, lifespan, health check
│   ├── routers/             # /api/v1: config, crawler, downloader, video
│   ├── services/
│   │   ├── crawler/         # site discovery → queue handoff
│   │   ├── downloader/      # worker, segment/HLS fetch, status events
│   │   ├── crud/            # persistence helpers
│   │   └── settings.py      # env defaults + DB overrides
│   ├── db/                  # engine, session, get_db dependency
│   ├── models/              # SQLAlchemy models
│   ├── schemas/             # Pydantic request/response contracts
│   └── tests/               # pytest suite
├── Dockerfile.backend       # FastAPI + FFmpeg image
├── Dockerfile.frontend      # static PWA build served by nginx
├── docker-compose.yml       # wires both together
├── Makefile                 # make up / down / logs / status
├── .env                     # local secrets/config (gitignored)
└── setup.sh                 # creates env/ and installs dev requirements
```

## Testing

```bash
source env/bin/activate
python -m pytest
```

The suite lives in `src/tests/` (14 tests) and covers URL enqueueing and validation, status-event recording, worker success/failure/stopped outcomes, and re-enqueueing of pending downloads after a restart. Add tests alongside the code you change — there is no CI yet, so tests must be run locally.

## Documentation

- [Contribution Guidelines](.github/CONTRIBUTING.md)
- [Security Policy](.github/SECURITY.md)
- [Support](.github/SUPPORT.md)

## Support This Project

If you find this project helpful and would like to support its development, consider the following:

- **Sponsorship**: Help fund the ongoing maintenance and development of this project by becoming a sponsor. Visit our [GitHub Sponsors page](https://github.com/sponsors/mramitdas).

- **Contribute**: Contribute to the project by submitting bug reports, feature requests, or pull requests. Check out our [Contribution Guidelines](.github/CONTRIBUTING.md) for more details.

- **Spread the Word**: Share this project with others who might find it useful. Give it a star on GitHub to show your appreciation.

Your support goes a long way in ensuring the continued improvement of this project. Thank you!

## Community and Code of Conduct

- Code of Conduct: [.github/CODE_OF_CONDUCT.md](.github/CODE_OF_CONDUCT.md)

## Contributing

If you'd like to contribute to this project, please read the [Contributing Guidelines](.github/CONTRIBUTING.md) and follow the Code of Conduct.

## License

[![CC0](https://licensebuttons.net/p/zero/1.0/88x31.png)](https://creativecommons.org/publicdomain/zero/1.0/)

To the extent possible under law, [mramitdas](https://github.com/mramitdas) has waived all copyright and related or neighboring rights to this work.

## Contact

For support or inquiries, please contact [mramitdas](https://github.com/mramitdas) at [mramitdas99@gmail.com](mailto:mramitdas99@gmail.com)
