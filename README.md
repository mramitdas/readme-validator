# SwiftGrab

[![License: CC0](https://img.shields.io/badge/license-CC0_1.0-lightgrey)](https://creativecommons.org/publicdomain/zero/1.0/)
[![CI](https://github.com/mramitdas/SwiftGrab/actions/workflows/ci.yml/badge.svg)](https://github.com/mramitdas/SwiftGrab/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.11-blue)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)

---

## 🚀 Quick Start

### With Docker (recommended)

```bash
docker compose up -d
```

### Native

```bash
# 1. Install dependencies
./setup.sh

# 2. Create .env (see below)
cp .env.example .env

# 3. Run the API
PYTHONPATH=src uvicorn main:app --reload

# 4. Run the web UI
cd frontend && npm install && npm run dev
```

Open **http://localhost:8080**.

---

## 📦 Features

- **Installable web app (PWA)** — install it from the browser ("Add to Home Screen") and it runs as a standalone app, no browser chrome.
- **Offline viewing** — the app shell and your completed downloads stay viewable with no network connection.
- **Parallel segmented downloads** — files are fetched in configurable segments (`PARALLEL_SEGMENTS`) for maximum throughput, including HLS streams.
- **Per-task controls** — pause, resume, or stop any individual download without disturbing the rest of the queue.
- **Live progress** — per-task speed, downloaded bytes, total size, ETA, and phase, polled straight from the queue API.
- **Download-complete notifications** — the browser tells you when a download finishes, even if the tab is in the background.
- **Pre-flight size probe** — samples the stream's segments up front so the UI can show a total size and ETA while downloading.
- **Integrity checks** — segments are retried on failure and every one must arrive intact; if the merged file comes out smaller than measured, the task is marked `failed`.
- **Concurrency limit** — at most `ACTIVE_DOWNLOAD_LIMIT` downloads run at once; paused tasks release their slot immediately, and total sockets are capped by `MAX_CONCURRENT_CONNECTIONS`.
- **Durable queue** — downloads are persisted in SQLite; anything still `Pending` when the server restarts is automatically re-enqueued on boot.
- **Crawl-to-queue** — point the crawler at a listing or search page, and every URL it discovers is handed straight to the download queue.
- **Runtime configuration** — change settings from the Settings page or the `/api/v1/config` API; no server restart required for most keys.
- **Light and dark themes** — the UI ships both, with a preference persisted in the browser.

## 📥 Demos

We recorded short demo videos using [CursorCam](https://cursorcam.vercel.app/): each video shows the key workflow in under 10 seconds.

| Feature | Video |
|---------|-------|
| [Single Add](docs/demos/add-single-20261117-154306-eebb/video.mp4) | Add a single YouTube URL |
| [Bulk Add](docs/demos/add-bulk-20261117-154438-209e/video.mp4) | Add multiple URLs at once |
| [Queue & Rail](docs/demos/queue-and-rail-20261117-154755-3d9f/video.mp4) | Expand the active downloads rail |
| [Theme Toggle](docs/demos/theme-toggle-20261117-154815-8d84/video.mp4) | Switch light/dark theme |

## 🛠️ Requirements

### With Docker (recommended)

- Docker Desktop
- Docker Compose v2+

### Native

- Python 3.11+
- Node.js 20+
- Git

## 🏃‍♂️ How to Use

### Running the API

```bash
PYTHONPATH=src uvicorn main:app --reload
```

The API listens on `http://localhost:8000`, with interactive Swagger docs at `http://localhost:8000/docs`.

### Running the Web UI

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:8080**. The UI talks to `http://localhost:8000` by default (override with `VITE_API_BASE_URL`, or from the Settings page at runtime).

### Using the Web UI

- **Add a single download** — paste a URL, click `Add`, watch it queue
- **Bulk add** — paste multiple URLs (one per line), click `Add all`
- **Pause/Resume/Stop** — control any individual download
- **Theme toggle** — switch light/dark mode (persisted in the browser)
- **Folder picker** — set where finished files are written
- **Crawler** — point at a listing page, and every discovered URL is queued

### Using the API

- `GET /api/v1/config` — read current settings
- `PUT /api/v1/config` — update settings (no restart required)
- `GET /api/v1/downloader/queue` — view queue state
- `POST /api/v1/downloader/add` — add a single download
- `POST /api/v1/downloader/add-bulk` — add multiple downloads
- `POST /api/v1/downloader/{id}/pause` — pause a download
- `POST /api/v1/downloader/{id}/resume` — resume a download
- `POST /api/v1/downloader/{id}/stop` — stop a download

## 📡 Supported Sites

SwiftGrab supports downloading HLS streams from most websites. It works with YouTube, Vimeo, Twitch, and any website that serves segmented video manifests. Configuration options like `PARALLEL_SEGMENTS`, `MAX_CONCURRENT_CONNECTIONS`, and `REQUEST_TIMEOUT` give you fine-grained control over throughput and behavior.

## 🛠️ Architecture

SwiftGrab consists of two main parts:

### Backend (Python/FastAPI)

- `src/` — Python backend using FastAPI, SQLAlchemy, and uvicorn
- SQLite-backed job queue with persistent state
- FFmpeg-based merge of segmented downloads
- CORS-enabled for browser integration
- Config API for runtime changes

### Frontend (React + TanStack Router)

- `frontend/` — React + TanStack Router for routing
- PWA manifest for installability
- Tailwind CSS for styling
- Soner for toast notifications
- CursorCam‑recorded demo videos in `docs/demos/`

## ⚙️ Configuration

All settings are stored in SQLite and can be changed via the Settings page or the API. Key settings include:

- `DOWNLOAD_DIR` — where finished files are written
- `ACTIVE_DOWNLOAD_LIMIT` — max concurrent downloads
- `PARALLEL_SEGMENTS` — segments fetched per file
- `MAX_CONCURRENT_CONNECTIONS` — total sockets across every download
- `REQUEST_TIMEOUT` — seconds before a request is given up on
- `USER_AGENT` — sent with every outbound request
- `CRAWLER_MAX_PAGES` / `CRAWLER_MAX_URLS` — crawl limits

Full list in the [Settings page](/settings).

## 📁 Project Structure

```
SwiftGrab/
├── docs/              # Documentation & demo videos
├── env/               # Python virtual environment
├── frontend/          # React web app
│   ├── src/           # React components & pages
│   ├── package.json   # Dependencies
│   └── vite.config.ts # Vite + PWA config
├── src/               # Python backend
│   ├── main.py        # Entry point
│   ├── routers/       # API routes
│   ├── models/        # SQLAlchemy models
│   └── routers/config.py  # Settings API
├── requirements/      # Python package requirements
├── .env               # Environment variables (gitignored)
├── .gitignore         # Git ignore rules
└── setup.sh           # Native installer script
```

## 🧪 Testing

```bash
# From the repo root
PYTHONPATH=src python -m pytest src/tests -q
# 31 tests, 0 failures
```

## 🎁 Support This Project

- Star the repository on GitHub
- Tweet about SwiftGrab
- Join the discussion on [Git Discussions](https://github.com/mramitdas/SwiftGrab/discussions)

## 👥 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/foo`)
3. Commit your changes (`git commit -m 'Add foo'`)
4. Push to the branch (`git push origin feature/foo`)
5. Open a Pull Request

Please follow the [Code of Conduct](.github/CODE_OF_CONDUCT.md).

## 📜 License

This project is dedicated to the public domain under the [CC0 1.0 Universal](https://creativecommons.org/publicdomain/zero/1.0/).

## 📬 Contact

- GitHub: [@mramitdas](https://github.com/mramitdas)
- Email: mramitdas@example.com

---

*SwiftGrab: The lightning-fast downloader that snatches files from the web in a flash, turning endless waits into instant wins. Perfect for binge-downloading videos, docs, or datasets without the buffer blues—grab, save, and scroll on!*
