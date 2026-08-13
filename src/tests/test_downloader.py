"""Tests for the DB-backed download add flow (single + bulk)."""

import pytest
from fastapi import HTTPException

import src.routers.downloader as dwn
from src.services.downloader.core import add_to_queue, get_queue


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

    async def fake(urls, model, db):
        return [_queue_item(url)], []

    monkeypatch.setattr(dwn, "db_add_to_queue", fake)

    resp = client.post(
        "/downloader/add", json={"url": url, "table_name": "milfnut"}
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

    async def fake(urls, model, db):
        return [], [url]

    monkeypatch.setattr(dwn, "db_add_to_queue", fake)

    resp = client.post(
        "/downloader/add", json={"url": url, "table_name": "milfnut"}
    )

    assert resp.status_code == 202
    body = resp.json()
    assert body["is_duplicate"] is True
    assert "already exists in DB, skipped" in body["message"]
    assert body["download"]["status"] == "duplicate"
    assert _download_queue == []  # nothing enqueued


def test_single_add_empty_url_400(client, monkeypatch):
    resp = client.post(
        "/downloader/add", json={"url": "   ", "table_name": "milfnut"}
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

    async def fake(urls, model, db):
        return [_queue_item(new_url), _queue_item(other)], [dup_url]

    monkeypatch.setattr(dwn, "db_add_to_queue", fake)

    resp = client.post(
        "/downloader/add-bulk",
        json={
            "urls": [new_url, dup_url, other],
            "table_name": "milfnut",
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
        "/downloader/add-bulk", json={"urls": [" ", ""], "table_name": "milfnut"}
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