#!/usr/bin/env python3
"""
End-to-end test against real HTTP URLs and the real PostgreSQL database.

What it does:

  1. Remuxes every video in the SwiftGrab download folder into HLS and
     serves them over HTTP — real URLs the app fetches.
  2. Boots the actual FastAPI app with its lifespan, so the DB-backed
     settings load, pending recovery, and status-drain task all run.
  3. POSTs /api/v1/downloader/add-bulk with all of them -> rows inserted
     as Pending, all four downloads running concurrently.
  4. Waits for the worker -> every row must flip to Done, every output file
     must match its source in duration and size.
  5. Adds a URL whose third segment returns 500 -> row must flip to Failed,
     with the segment error surfaced, and no output file left behind.
  6. Resumes the failed task and confirms it is re-queued and fails again.

Usage:  python scripts/e2e_db.py
Exit code 0 == every check passed.
"""

import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

SOURCE_DIR = Path.home() / "Downloads" / "SwiftGrab"

# Deliberately well below PARALLEL_SEGMENTS (32) so we can prove the cap
# trims the per-download worker count end to end.
CAP = 16

WORKER_RE = re.compile(r"downloading with (\d+) parallel workers")


class Tee(io.TextIOBase):
    """Duplicate stdout so we can both show and assert on worker log lines."""

    def __init__(self, *streams):
        self.streams = streams

    def write(self, text):
        for stream in self.streams:
            try:
                stream.write(text)
                stream.flush()
            except Exception:
                pass
        return len(text)

    def flush(self):
        for stream in self.streams:
            try:
                stream.flush()
            except Exception:
                pass


class Handler(BaseHTTPRequestHandler):
    """Stand-in CDN: serves the HLS directory, plus a playlist whose third
    segment always returns 500."""

    root = None
    protocol_version = "HTTP/1.1"
    broken_playlist = b""

    def log_message(self, *args):
        pass

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/broken.m3u8":
            self._send(200, self.broken_playlist)
        elif path == "/bad.ts":
            self._send(500, b"segment origin refused")
        else:
            target = Path(self.root) / path.lstrip("/")
            if target.is_file():
                self._send(200, target.read_bytes())
            else:
                self._send(404, b"not found")

    def _send(self, status, body):
        self.send_response(status)
        self.send_header("Content-Type", "application/octet-stream")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(body)
        self.close_connection = True


class Report:
    def __init__(self):
        self.rows = []

    def check(self, name, condition, detail=""):
        self.rows.append((name, bool(condition)))
        print(f"  [{'PASS' if condition else 'FAIL'}] {name}"
              + (f"  ({detail})" if detail else ""))

    @property
    def failed(self):
        return [name for name, ok in self.rows if not ok]


def ffprobe(path, field):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", f"format={field}",
         "-of", "csv=p=0", str(path)],
        capture_output=True, text=True, check=True,
    )
    return out.stdout.strip()


def build_hls(source: Path, dest: Path, name: str) -> int:
    """Remux `source` into `dest/{name}.m3u8` with `{name}_%03d.ts` segments."""
    dest.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
         "-i", str(source), "-c", "copy", "-f", "hls",
         "-hls_time", "6", "-hls_list_size", "0",
         "-hls_segment_filename", str(dest / f"{name}_%03d.ts"),
         str(dest / f"{name}.m3u8")],
        check=True,
    )
    return len(list(dest.glob(f"{name}_*.ts")))


def db_connect():
    url = os.environ["DATABASE_URL"]
    # SQLite URL already has correct format: sqlite+aiosqlite:///./swiftgrab.db
    # Strip dialect prefix for sqlite3.connect compatibility
    if url.startswith("sqlite+"):
        url = url.replace("sqlite+", "")
    return sqlite3.connect(url)


def db_status(connection, link):
    with connection.cursor() as cur:
        cur.execute("SELECT status FROM downloads WHERE link = ?", (link,))
        row = cur.fetchone()
    return row[0] if row else None


def db_delete(connection, links):
    links = [link for link in links if link]
    if not links:
        return
    with connection.cursor() as cur:
        cur.execute("DELETE FROM downloads WHERE link = ANY(?)", (links,))
    connection.commit()


def wait_for_all(client, links, timeout):
    """Poll the queue API until every link reaches a terminal bucket."""
    remaining = set(links)
    found = {}
    deadline = time.time() + timeout
    while remaining and time.time() < deadline:
        queue = client.get("/api/v1/downloader/queue").json()
        for bucket in ("completed", "failed", "stopped"):
            for item in queue[bucket]:
                if item["url"] in remaining:
                    found[item["url"]] = item
                    remaining.discard(item["url"])
        if remaining:
            time.sleep(0.5)
    if remaining:
        raise TimeoutError(f"still unfinished: {sorted(remaining)}")
    return found


def wait_for_db(connection, links, expected, timeout=20):
    deadline = time.time() + timeout
    states = {}
    while time.time() < deadline:
        states = {link: db_status(connection, link) for link in links}
        if all(state == expected for state in states.values()):
            return states
        time.sleep(0.5)
    return states


def main():
    sources = sorted(SOURCE_DIR.glob("*.mp4"))
    if not sources:
        print(f"no videos found in {SOURCE_DIR}", file=sys.stderr)
        return 2

    work = Path(tempfile.mkdtemp(prefix="swiftgrab_e2e_"))
    stream_dir = work / "stream"
    download_dir = work / "downloads"

    # Set before importing src.* so load_dotenv() cannot override them.
    os.environ["DOWNLOAD_DIR"] = str(download_dir)
    os.environ["MAX_CONCURRENT_CONNECTIONS"] = str(CAP)
    os.environ["NO_PROXY"] = os.environ["no_proxy"] = "127.0.0.1,localhost"
    for key in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"):
        os.environ.pop(key, None)

    captured = io.StringIO()
    real_stdout = sys.stdout
    sys.stdout = Tee(real_stdout, captured)

    report = Report()
    connection = None
    server = None
    urls = []
    broken_url = None

    try:
        # --- build HLS for every source video ---
        jobs = []
        for index, source in enumerate(sources):
            name = f"v{index}"
            segments = build_hls(source, stream_dir, name)
            jobs.append({
                "name": name,
                "source": source,
                "label": source.name[:52],
                "segments": segments,
                "duration": float(ffprobe(source, "duration")),
                "size": source.stat().st_size,
            })
        ts_total = sum(p.stat().st_size for p in stream_dir.glob("*.ts"))
        print(f"sources: {len(jobs)} videos, "
              f"{sum(j['size'] for j in jobs)} bytes")
        print(f"hls    : {sum(j['segments'] for j in jobs)} segments, "
              f"{ts_total} bytes of .ts")
        for job in jobs:
            print(f"  - {job['name']}: {job['segments']:>3} segments  "
                  f"{job['duration']:>7.2f}s  {job['size']:>10} B  {job['label']}")

        # Playlist whose first two segments are real and third always 500s.
        first = sorted(stream_dir.glob("v0_*.ts"))
        Handler.broken_playlist = (
            "#EXTM3U\n#EXT-X-VERSION:3\n#EXT-X-TARGETDURATION:6\n"
            "#EXT-X-MEDIA-SEQUENCE:0\n"
            + "".join(f"#EXTINF:6.0,\n{p.name}\n" for p in first[:2])
            + "#EXTINF:6.0,\nbad.ts\n#EXT-X-ENDLIST\n"
        ).encode()

        Handler.root = str(stream_dir)
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{server.server_address[1]}"
        urls = [f"{base}/{job['name']}.m3u8" for job in jobs]
        for job, url in zip(jobs, urls):
            job["url"] = url
        broken_url = f"{base}/broken.m3u8"
        print(f"url    : {base}/v*.m3u8")

        # Importing src.main loads .env, so DATABASE_URL is available now.
        from fastapi.testclient import TestClient
        from src.main import app

        connection = db_connect()
        db_delete(connection, urls + [broken_url])  # idempotent reruns

        with TestClient(app) as client:
            health = client.get("/").json()
            report.check(
                "app boots with real DB",
                health["database"]["status"] == "healthy",
                health["database"]["status"],
            )

            # --- Scenario A: every video -> Done + complete file ---
            print("\nscenario A: download all videos")
            resp = client.post(
                "/api/v1/downloader/add-bulk",
                json={"urls": urls, "table_name": "downloads"},
            )
            report.check("POST /add-bulk returns 202", resp.status_code == 202,
                         str(resp.status_code))
            body = resp.json()
            report.check(f"bulk added all {len(urls)} videos",
                         body["added_count"] == len(urls)
                         and body["duplicate_count"] == 0,
                         f"added={body['added_count']} dupes={body['duplicate_count']}")

            items = wait_for_all(client, urls, timeout=300)

            for job in jobs:
                label = job["name"]
                item = items.get(job["url"], {})
                report.check(f"{label}: queue completed",
                             item.get("status") == "completed",
                             item.get("status", "missing"))
                report.check(f"{label}: progress is 100",
                             item.get("progress") == 100.0,
                             str(item.get("progress")))

                out = Path(item.get("file_path") or "")
                report.check(f"{label}: output file exists", out.is_file(), str(out))
                if not out.is_file():
                    continue
                out_size = out.stat().st_size
                out_duration = float(ffprobe(out, "duration"))
                print(f"  {label}: {job['size']} -> {out_size} B  "
                      f"{job['duration']:.2f} -> {out_duration:.2f}s  "
                      f"{out_size / job['size']:.4f} of source")
                report.check(
                    f"{label}: duration matches source",
                    abs(out_duration - job["duration"]) <= 1.0,
                    f"{out_duration:.2f}s vs {job['duration']:.2f}s",
                )
                report.check(
                    f"{label}: size at least 85% of source",
                    out_size >= job["size"] * 0.85,
                    f"{out_size} vs {job['size']}",
                )

            worker_counts = [
                int(match) for match in
                WORKER_RE.findall(captured.getvalue())
            ]
            report.check(f"one worker pool per download ({len(worker_counts)} seen)",
                         len(worker_counts) >= len(urls),
                         str(worker_counts))
            report.check(f"every pool stayed within the cap of {CAP}",
                         worker_counts and max(worker_counts) <= CAP,
                         f"max={max(worker_counts) if worker_counts else 'n/a'} "
                         f"(PARALLEL_SEGMENTS is 32)")

            states = wait_for_db(connection, urls, "Done")
            report.check("all DB rows flipped to Done",
                         all(state == "Done" for state in states.values()),
                         str(states))

            # --- Scenario B: one segment 500s -> Failed, no output ---
            print("\nscenario B: segments hard-fail")
            resp = client.post(
                "/api/v1/downloader/add",
                json={"url": broken_url, "table_name": "downloads"},
            )
            report.check("POST /add returns 202", resp.status_code == 202,
                         str(resp.status_code))

            item = wait_for_all(client, [broken_url], timeout=120)[broken_url]
            report.check("queue reports failed", item["status"] == "failed",
                         item["status"])
            report.check("error names the failing segments",
                         "segments failed after retries" in (item["error"] or ""),
                         (item["error"] or "")[:180])
            report.check("no output file written",
                         not item["file_path"]
                         or not Path(item["file_path"]).exists(),
                         str(item["file_path"]))

            states = wait_for_db(connection, [broken_url], "Failed")
            report.check("DB row flipped to Failed",
                         states[broken_url] == "Failed", str(states))

            # --- Scenario C: the failed task is restartable ---
            print("\nscenario C: resume the failed task")
            resumed = client.post(f"/api/v1/downloader/{item['id']}/resume").json()
            report.check("resume re-queues the failed task",
                         resumed["status"] == "queued", resumed["status"])
            again = wait_for_all(client, [broken_url], timeout=120)[broken_url]
            report.check("re-run fails again (origin still broken)",
                         again["status"] == "failed", again["status"])

    finally:
        sys.stdout = real_stdout
        if connection is not None:
            try:
                db_delete(connection, urls + [broken_url])
            except Exception as exc:
                print(f"cleanup failed: {exc}")
            connection.close()
        if server is not None:
            server.shutdown()
            server.server_close()
        shutil.rmtree(work, ignore_errors=True)

    print("\n" + "=" * 60)
    if report.failed:
        print(f"FAILED ({len(report.failed)} of {len(report.rows)} checks):")
        for name in report.failed:
            print(f"  - {name}")
        return 1
    print(f"ALL {len(report.rows)} CHECKS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
