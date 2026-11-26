"""Tests for the DB-backed download add flow (single + bulk)."""

import asyncio

import pytest
from fastapi import HTTPException

import src.routers.downloader as dwn
from src.services.downloader.core import (
    add_to_queue,
    flush_status_events,
    get_queue,
    record_status,
    recover_pending_downloads,
)
from src.models.base import StatusEnum


def _queue_item(url, status="queued", _id="dl-1"):
    return {
        "id": _id,
        "url": url,
        "title": "",
        "status": status,
        "added_at": None,
        "started_at": None,
        "completed_at": None,
        "file_path": None,
        "error": None,
        "progress": 0.0,
        "bytes_downloaded": 0,
        "total_bytes": 0,
        "speed": 0.0,
        "eta": None,
        "phase": status,
    }


# --- Router behavior (db_add_to_queue mocked) ----------------------------


def test_single_add_new_url(client, monkeypatch):
    url = "https://milfnut.com/video1"

    async def fake(urls, model, db, site_token="milfnut"):
        return [_queue_item(url)], []

    monkeypatch.setattr(dwn, "db_add_to_queue", fake)

    resp = client.post(
        "/downloader/add", json={"url": url, "table_name": "downloads"}
    )

    assert resp.status_code == 202
    body = resp.json()
    assert body["is_duplicate"] is False
    assert "added to download queue" in body["message"]
    assert body["download"]["url"] == url
    assert body["download"]["status"] == "queued"


def test_single_add_duplicate_not_queued(client, monkeypatch):
    url = "https://milfnut.com/dupe"
    from src.services.downloader.core import _download_queue

    _download_queue.clear()

    async def fake(urls, model, db, site_token="milfnut"):
        return [], [url]

    monkeypatch.setattr(dwn, "db_add_to_queue", fake)

    resp = client.post(
        "/downloader/add", json={"url": url, "table_name": "downloads"}
    )

    assert resp.status_code == 202
    body = resp.json()
    assert body["is_duplicate"] is True
    assert "already exists in DB, skipped" in body["message"]
    assert body["download"]["status"] == "duplicate"
    assert _download_queue == []  # nothing enqueued


def test_single_add_empty_url_400(client, monkeypatch):
    resp = client.post(
        "/downloader/add", json={"url": "   ", "table_name": "downloads"}
    )
    assert resp.status_code == 400


def test_single_add_invalid_table_400(client, monkeypatch):
    resp = client.post(
        "/downloader/add", json={"url": "https://x.com/v", "table_name": "nope"}
    )
    assert resp.status_code == 400


def test_bulk_add_mixed_new_and_duplicates(client, monkeypatch):
    new_url = "https://milfnut.com/new1"
    dup_url = "https://milfnut.com/dupe1"
    other = "https://milfnut.com/new2"

    async def fake(urls, model, db, site_token="milfnut"):
        return [_queue_item(new_url), _queue_item(other)], [dup_url]

    monkeypatch.setattr(dwn, "db_add_to_queue", fake)

    resp = client.post(
        "/downloader/add-bulk",
        json={
            "urls": [new_url, dup_url, other],
            "table_name": "downloads",
        },
    )

    assert resp.status_code == 202
    body = resp.json()
    assert body["added_count"] == 2
    assert body["duplicate_count"] == 1
    assert "2 duplicates skipped" in body["message"] or "1 duplicates skipped" in body["message"]
    assert len(body["downloads"]) == 2


def test_bulk_add_no_urls_400(client, monkeypatch):
    resp = client.post(
        "/downloader/add-bulk", json={"urls": [" ", ""], "table_name": "downloads"}
    )
    assert resp.status_code == 400


def test_model_for_unknown_table_raises():
    with pytest.raises(HTTPException) as exc:
        dwn._model_for("unknown")
    assert exc.value.status_code == 400


# --- In-memory queue behavior (no DB) ------------------------------------


def test_add_to_queue_enqueues_item(monkeypatch):
    from src.services.downloader.core import _download_queue

    # Prevent the real worker thread from attempting a network download.
    monkeypatch.setattr(
        "src.services.downloader.core._ensure_worker", lambda: None
    )
    _download_queue.clear()
    item = add_to_queue("https://milfnut.com/v")
    assert item["status"] == "queued"
    assert item["phase"] == "queued"
    assert item["id"]
    assert get_queue() and get_queue()[0]["url"] == "https://milfnut.com/v"


# --- Terminal status persistence -------------------------------------------


def test_record_status_appends_event(monkeypatch):
    import src.services.downloader.core as core

    core._status_events.clear()
    record_status("https://milfnut.com/x", StatusEnum.Done)
    assert core._status_events == [("https://milfnut.com/x", StatusEnum.Done)]


def test_flush_status_events_calls_update_statuses(monkeypatch):
    import src.services.downloader.core as core

    core._status_events.clear()
    record_status("https://milfnut.com/a", StatusEnum.Done)
    record_status("https://milfnut.com/b", StatusEnum.Failed)

    calls = []

    async def fake_update_statuses(model, updates, db=None):
        calls.append((model, updates))

    monkeypatch.setattr(
        "src.services.crud.utils.update_statuses", fake_update_statuses
    )
    processed = asyncio.run(flush_status_events(db=object()))
    assert processed == 2
    assert len(calls) == 1
    _, updates = calls[0]
    assert ("https://milfnut.com/a", StatusEnum.Done) in updates
    assert ("https://milfnut.com/b", StatusEnum.Failed) in updates
    assert core._status_events == []  # drained


def test_worker_records_done_on_success(monkeypatch, tmp_path):
    import src.services.downloader.core as core

    core._status_events.clear()
    core._active_downloads.clear()
    core._controls.clear()

    item = {
        "id": "dl-ok",
        "url": "https://milfnut.com/video-ok",
        "title": "",
        "status": "downloading",
        "phase": "downloading",
    }
    core._active_downloads[item["id"]] = item

    monkeypatch.setattr(
        "src.services.downloader.core._SITE_EXTRACTORS",
        {
            "milfnut": lambda url: {
                "url": "https://cdn.example/hls.m3u8",
                "title": "Nice Video",
            }
        },
    )
    monkeypatch.setattr(
        "src.services.downloader.core.probe_stream_size",
        lambda *a, **k: (1000, 1),
    )

    def fake_download(*a, **k):
        path = tmp_path / "Nice Video.mp4"
        path.write_bytes(b"x" * 1000)
        return str(path)

    monkeypatch.setattr(
        "src.services.downloader.core.download_hls_parallel", fake_download
    )

    core._download_worker(item)
    assert item["status"] == "completed"
    assert item["title"] == "Nice Video"
    assert core._status_events == [
        ("https://milfnut.com/video-ok", StatusEnum.Done)
    ]


def test_worker_records_failed_on_error(monkeypatch):
    import src.services.downloader.core as core

    core._status_events.clear()
    core._active_downloads.clear()
    core._controls.clear()

    item = {
        "id": "dl-err",
        "url": "https://milfnut.com/video-err",
        "title": "",
        "status": "downloading",
        "phase": "downloading",
    }
    core._active_downloads[item["id"]] = item

    def boom(*a, **k):
        raise RuntimeError("network broke")

    monkeypatch.setattr(
        "src.services.downloader.core._SITE_EXTRACTORS",
        {"milfnut": lambda url: {"url": "https://cdn.example/hls.m3u8", "title": "X"}},
    )
    monkeypatch.setattr("src.services.downloader.core.probe_stream_size", boom)

    core._download_worker(item)
    assert item["status"] == "failed"
    assert core._status_events == [
        ("https://milfnut.com/video-err", StatusEnum.Failed)
    ]


def test_worker_unsupported_site_token_fails(monkeypatch):
    import src.services.downloader.core as core

    core._status_events.clear()
    core._active_downloads.clear()
    core._controls.clear()

    item = {
        "id": "dl-bad-site",
        "url": "https://example.com/video",
        "title": "",
        "status": "downloading",
        "phase": "downloading",
        "site_token": "unknownsite",
    }
    core._active_downloads[item["id"]] = item

    core._download_worker(item)
    assert item["status"] == "failed"
    assert "Unsupported site token" in item["error"]


def test_worker_stopped_records_nothing(monkeypatch):
    from src.services.downloader.hls import DownloadCancelled
    import src.services.downloader.core as core

    core._status_events.clear()
    core._active_downloads.clear()
    core._controls.clear()

    item = {
        "id": "dl-stop",
        "url": "https://milfnut.com/video-stop",
        "title": "",
        "status": "downloading",
        "phase": "downloading",
    }
    core._active_downloads[item["id"]] = item

    monkeypatch.setattr(
        "src.services.downloader.core._SITE_EXTRACTORS",
        {"milfnut": lambda url: {"url": "https://cdn.example/hls.m3u8", "title": "X"}},
    )
    monkeypatch.setattr(
        "src.services.downloader.core.probe_stream_size",
        lambda *a, **k: (1000, 1),
    )
    monkeypatch.setattr(
        "src.services.downloader.core.download_hls_parallel",
        lambda *a, **k: (_ for _ in ()).throw(DownloadCancelled()),
    )

    core._download_worker(item)
    assert item["status"] == "stopped"
    assert core._status_events == []  # stays Pending in the DB


def test_recover_pending_downloads_enqueues_pending(monkeypatch):
    import src.services.downloader.core as core

    queued_urls = []

    class FakeSession:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *exc):
            return False

    async def fake_fetch_pending(model, db=None):
        return ["https://milfnut.com/p1", "https://milfnut.com/p2"]

    def fake_add(url):
        queued_urls.append(url)

    monkeypatch.setattr(
        "src.db.database.AsyncSessionLocal", lambda: FakeSession()
    )
    monkeypatch.setattr(
        "src.services.crud.utils.fetch_pending_links", fake_fetch_pending
    )
    monkeypatch.setattr(
        "src.services.downloader.core.add_to_queue", fake_add
    )

    recovered = asyncio.run(recover_pending_downloads())
    assert recovered == 2
    assert queued_urls == [
        "https://milfnut.com/p1",
        "https://milfnut.com/p2",
    ]


# --- Truncation guards ------------------------------------------------------


def _prime_worker(core, monkeypatch, tmp_path, probe, download):
    core._status_events.clear()
    core._active_downloads.clear()
    core._controls.clear()

    item = {
        "id": "dl-guard",
        "url": "https://milfnut.com/video-guard",
        "title": "",
        "status": "downloading",
        "phase": "downloading",
    }
    core._active_downloads[item["id"]] = item
    monkeypatch.setattr(
        "src.services.downloader.core._SITE_EXTRACTORS",
        {"milfnut": lambda url: {"url": "https://cdn.example/hls.m3u8", "title": "X"}},
    )
    monkeypatch.setattr("src.services.downloader.core.probe_stream_size", probe)
    monkeypatch.setattr("src.services.downloader.core.download_hls_parallel", download)
    return item


def test_worker_fails_when_output_smaller_than_probed_total(
    monkeypatch, tmp_path
):
    import src.services.downloader.core as core

    def fake_download(*a, **k):
        path = tmp_path / "short.mp4"
        path.write_bytes(b"x" * 100)
        return str(path)

    item = _prime_worker(
        core,
        monkeypatch,
        tmp_path,
        probe=lambda *a, **k: (1000, 1),
        download=fake_download,
    )

    core._download_worker(item)

    assert item["status"] == "failed"
    assert "Truncated" in item["error"] or "bytes" in item["error"]
    assert core._status_events == [
        ("https://milfnut.com/video-guard", StatusEnum.Failed)
    ]


def test_worker_fails_when_output_file_missing(monkeypatch, tmp_path):
    import src.services.downloader.core as core

    item = _prime_worker(
        core,
        monkeypatch,
        tmp_path,
        probe=lambda *a, **k: (1000, 1),
        download=lambda *a, **k: str(tmp_path / "never-written.mp4"),
    )

    core._download_worker(item)

    assert item["status"] == "failed"
    assert item["error"]


def test_worker_caps_segment_workers_by_connection_budget(monkeypatch, tmp_path):
    import src.services.downloader.core as core

    captured = {}

    def fake_download(url, path, **kwargs):
        captured["max_workers"] = kwargs.get("max_workers")
        out = tmp_path / "capped.mp4"
        out.write_bytes(b"x" * 1000)
        return str(out)

    item = _prime_worker(
        core,
        monkeypatch,
        tmp_path,
        probe=lambda *a, **k: (1000, 1),
        download=fake_download,
    )
    # item itself is one of the 8 active downloads.
    for i in range(7):
        core._active_downloads[f"other-{i}"] = {"status": "downloading"}

    monkeypatch.setattr("src.services.downloader.core.get_parallel_segments", lambda: 32)
    monkeypatch.setattr(
        "src.services.downloader.core.get_max_concurrent_connections", lambda: 64
    )

    core._download_worker(item)

    assert item["status"] == "completed"
    assert captured["max_workers"] == 8