# src/services/downloader/core.py - Download queue with FCFS and configurable concurrency

import asyncio
import os
import re
import threading
import time
import uuid
from datetime import datetime
from typing import Callable, Dict, List, Optional, Tuple

from src.core.config import (
    get_active_download_limit,
    get_download_dir,
    get_max_concurrent_connections,
    get_parallel_segments,
    segments_for_downloads,
)
from src.models.base import StatusEnum
from src.models.milfnut import MilfNut
from src.services.downloader.hls import (
    DownloadCancelled,
    download_hls_parallel,
    probe_stream_size,
)
from src.services.downloader.milfnut import extract_download_url

# In-memory download queue (FCFS)
_download_queue: List[dict] = []
_active_downloads: Dict[str, dict] = {}
_completed_downloads: Dict[str, dict] = {}
_failed_downloads: Dict[str, dict] = {}
_stopped_downloads: Dict[str, dict] = {}

# Threading lock for queue operations
_queue_lock = threading.Lock()

# Per-download control events: id -> {"pause": Event, "cancel": Event}
_controls: Dict[str, Dict[str, threading.Event]] = {}

# Worker thread
_worker_thread: Optional[threading.Thread] = None
_worker_running = False

# Site tables whose rows own download status. Terminal statuses (Done/Failed)
# are persisted back to these tables so they survive a restart.
_DOWNLOAD_MODELS = [MilfNut]

# Site token -> download-link extractor. Adding a site means adding one entry
# here; all sites share the single `downloads` table.
_SITE_EXTRACTORS: Dict[str, Callable[[str], dict]] = {
    "milfnut": extract_download_url,
}

# Thread-safe channel of (link, StatusEnum) terminal transitions to persist.
_status_events: List[Tuple[str, StatusEnum]] = []
_status_events_lock = threading.Lock()

# An output smaller than this fraction of the probed size is treated as a
# truncated download rather than a completed one. Remuxing MPEG-TS to MP4
# drops 5-21% of the raw segment bytes (measured locally), so the threshold
# has to sit well below that. Segment-level checks in the hls module are the
# exact guard; this only catches gross truncation, and a false "failed" on a
# good file would be worse than a lenient pass.
_MIN_OUTPUT_RATIO = 0.70


def record_status(url: str, status: StatusEnum) -> None:
    """Mark a URL as having reached a terminal status; drained to the DB."""
    with _status_events_lock:
        _status_events.append((url, status))


def _get_controls(download_id: str) -> Dict[str, threading.Event]:
    """Get (or lazily create) the pause/cancel events for a download."""
    with _queue_lock:
        controls = _controls.get(download_id)
        if controls is None:
            controls = {"pause": threading.Event(), "cancel": threading.Event()}
            _controls[download_id] = controls
        return controls


def _sanitize_filename(name: str) -> str:
    """Sanitize a filename to be safe on the filesystem."""
    # Remove invalid characters
    name = re.sub(r'[<>:"/\\|?*]', "_", name)
    # Remove control characters
    name = "".join(c for c in name if ord(c) >= 32)
    # Trim length
    return name[:200].strip()


def add_to_queue(
    url: str, title: str = "", site_token: str = "milfnut"
) -> dict:
    """
    Add a URL to the download queue (FCFS).
    Returns the queue item dict.
    """
    item = {
        "id": str(uuid.uuid4()),
        "url": url,
        "title": title,
        "site_token": site_token,
        "status": "queued",
        "added_at": datetime.utcnow().isoformat() + "Z",
        "started_at": None,
        "completed_at": None,
        "file_path": None,
        "error": None,
        "progress": 0.0,
        "bytes_downloaded": 0,
        "total_bytes": 0,
        "speed": 0.0,
        "eta": None,
        "phase": "queued",
    }
    with _queue_lock:
        _download_queue.append(item)
    _ensure_worker()
    return item


def add_bulk_to_queue(
    urls: List[str], site_token: str = "milfnut"
) -> List[dict]:
    """Add multiple URLs to the download queue."""
    items = []
    for url in urls:
        items.append(add_to_queue(url, site_token=site_token))
    return items


def get_queue() -> List[dict]:
    """Get the current download queue."""
    with _queue_lock:
        return list(_download_queue)


def get_active_downloads() -> List[dict]:
    """Get currently active downloads."""
    with _queue_lock:
        return list(_active_downloads.values())


def get_completed_downloads() -> List[dict]:
    """Get completed downloads."""
    with _queue_lock:
        return list(_completed_downloads.values())


def get_failed_downloads() -> List[dict]:
    """Get failed downloads."""
    with _queue_lock:
        return list(_failed_downloads.values())


def get_stopped_downloads() -> List[dict]:
    """Get stopped downloads."""
    with _queue_lock:
        return list(_stopped_downloads.values())


def get_all_downloads() -> List[dict]:
    """Get all downloads (queued, active, completed, failed, stopped)."""
    with _queue_lock:
        return (
            list(_download_queue)
            + list(_active_downloads.values())
            + list(_completed_downloads.values())
            + list(_failed_downloads.values())
            + list(_stopped_downloads.values())
        )


def get_download(download_id: str) -> Optional[dict]:
    """Get a specific download by ID."""
    with _queue_lock:
        for item in _download_queue:
            if item["id"] == download_id:
                return item
        for item in _active_downloads.values():
            if item["id"] == download_id:
                return item
        for item in _completed_downloads.values():
            if item["id"] == download_id:
                return item
        for item in _failed_downloads.values():
            if item["id"] == download_id:
                return item
        for item in _stopped_downloads.values():
            if item["id"] == download_id:
                return item
    return None


def _ensure_worker():
    """Start the worker thread if not already running."""
    global _worker_thread, _worker_running
    if _worker_thread is None or not _worker_thread.is_alive():
        _worker_running = True
        _worker_thread = threading.Thread(target=_worker_loop, daemon=True)
        _worker_thread.start()


def _worker_loop():
    """Main worker loop: FCFS queue processing with configurable concurrency."""
    global _worker_running
    while _worker_running:
        # Check if we can start more downloads
        with _queue_lock:
            # Paused items keep their worker/state for in-place resume but
            # don't occupy a concurrency slot.
            active_count = sum(
                1
                for item in _active_downloads.values()
                if item.get("status") != "paused"
            )
            available_slots = get_active_download_limit() - active_count

            if available_slots > 0 and _download_queue:
                # FCFS: take the first item from the queue
                item = _download_queue.pop(0)
                item["status"] = "downloading"
                item["started_at"] = datetime.utcnow().isoformat() + "Z"
                _active_downloads[item["id"]] = item
            else:
                item = None

        if item:
            # Start download in a separate thread
            thread = threading.Thread(
                target=_download_worker, args=(item,), daemon=True
            )
            thread.start()
        else:
            # No work to do, sleep briefly
            time.sleep(1)


def _segment_budget() -> int:
    """
    Segment workers this download may use without blowing past the global
    connection cap. 8 concurrent downloads at 32 segments each is 256 sockets,
    which is enough to make an origin start dropping connections mid-body.
    """
    with _queue_lock:
        active = sum(
            1 for item in _active_downloads.values() if item.get("status") != "paused"
        )
    return segments_for_downloads(
        get_parallel_segments(), get_max_concurrent_connections(), active
    )


def _verify_output(file_path: str, expected_bytes: int) -> None:
    """Raise if the merged file is missing, empty, or clearly truncated."""
    actual = os.path.getsize(file_path) if os.path.exists(file_path) else 0
    if actual <= 0:
        raise RuntimeError(f"Download produced no output file: {file_path}")
    if expected_bytes > 0 and actual < expected_bytes * _MIN_OUTPUT_RATIO:
        raise RuntimeError(
            f"Truncated download: wrote {actual} bytes but measured "
            f"{expected_bytes} bytes"
        )


def _update_progress(item: dict, completed: int, total: int, bytes_dl: int):
    """Update download progress for an item."""
    with _queue_lock:
        item["progress"] = (completed / total * 100) if total > 0 else 0
        item["bytes_downloaded"] = bytes_dl
        item["phase"] = "downloading"

        # Compute speed (bytes/sec) and ETA (seconds) from elapsed time.
        start_ts = item.get("_start_ts")
        if start_ts is not None:
            elapsed = time.monotonic() - start_ts
            speed_bps = bytes_dl / elapsed if elapsed > 0 else 0
            item["speed"] = speed_bps / 1024 / 1024  # MB/s
            total_bytes = item.get("total_bytes") or 0
            remaining = total_bytes - bytes_dl
            if total_bytes > 0 and speed_bps > 0:
                item["eta"] = format_eta(remaining / speed_bps)
            else:
                item["eta"] = None
            # Progress % against the known total size when available.
            if total_bytes > 0:
                pct = (bytes_dl / total_bytes * 100) if bytes_dl > 0 else 0
                item["progress"] = min(pct, 100.0)


def _download_worker(item: dict):
    """Download a single item using parallel HLS segment downloader."""
    controls = _get_controls(item["id"])

    def still_owns() -> bool:
        """This worker still owns the download iff its controls are the live ones.
        A stop (paused path) pops controls immediately, and a resume creates fresh
        ones, so comparing identity prevents a stale worker from clobbering a
        re-queued or restarted item."""
        return _controls.get(item["id"]) is controls

    try:
        # Extract the actual download URL via the site's extractor
        download_url = item["url"]
        title = item["title"]

        token = item.get("site_token") or "milfnut"
        extractor = _SITE_EXTRACTORS.get(token)
        if extractor is None:
            raise ValueError(f"Unsupported site token: {token}")
        info = extractor(item["url"])
        download_url = info["url"]
        if not title:
            title = info.get("title") or ""
            if title:
                item["title"] = title

        # Create download directory
        os.makedirs(get_download_dir(), exist_ok=True)

        # Pre-flight size probe: fetch total size + segment count so the UI can
        # show size/ETA before the download begins.
        with _queue_lock:
            item["phase"] = "measuring"
            item["total_bytes"] = 0
        total_bytes, _seg_count = probe_stream_size(
            download_url,
            cancel_event=controls["cancel"],
            pause_event=controls["pause"],
        )

        # Sanitize title for filename
        safe_title = _sanitize_filename(title) if title else f"video_{item['id'][:8]}"
        output_path = os.path.join(get_download_dir(), f"{safe_title}.mp4")

        # Report the measured size, start the speed/ETA clock (after the probe),
        # and switch to downloading.
        with _queue_lock:
            item["total_bytes"] = total_bytes
            item["phase"] = "downloading"
            item["_start_ts"] = time.monotonic()

        # Download using parallel HLS segment downloader with progress callback
        def progress_cb(completed, total, bytes_dl):
            _update_progress(item, completed, total, bytes_dl)

        file_path = download_hls_parallel(
            download_url,
            output_path,
            max_workers=_segment_budget(),
            progress_callback=progress_cb,
            cancel_event=controls["cancel"],
            pause_event=controls["pause"],
        )

        # A file that is missing, empty, or far smaller than the measured
        # size means the stream was truncated — fail it rather than record
        # a short file as a completed download.
        _verify_output(file_path, total_bytes)

        # Update item as completed — only if this worker still owns the slot.
        # A stop (paused path) may have already moved the item out.
        with _queue_lock:
            if not still_owns():
                return
            item["status"] = "completed"
            item["completed_at"] = datetime.utcnow().isoformat() + "Z"
            item["file_path"] = file_path
            item["progress"] = 100.0
            item["phase"] = "completed"
            item["speed"] = 0.0
            item["eta"] = None
            _active_downloads.pop(item["id"], None)
            _completed_downloads[item["id"]] = item
            _controls.pop(item["id"], None)

        record_status(item["url"], StatusEnum.Done)
        print(f"✅ Downloaded: {title} -> {file_path}")

    except DownloadCancelled:
        # User requested stop; temp files already cleaned by hls module.
        with _queue_lock:
            if not still_owns():
                return
            item["status"] = "stopped"
            item["completed_at"] = datetime.utcnow().isoformat() + "Z"
            item["error"] = "Stopped by user"
            item["phase"] = "stopped"
            item["speed"] = 0.0
            item["eta"] = None
            _active_downloads.pop(item["id"], None)
            _stopped_downloads[item["id"]] = item
            _controls.pop(item["id"], None)
        print(f"⏹️ Stopped: {item['url']}")

    except Exception as e:
        # Update item as failed
        with _queue_lock:
            if not still_owns():
                return
            item["status"] = "failed"
            item["completed_at"] = datetime.utcnow().isoformat() + "Z"
            item["error"] = str(e)
            item["phase"] = "failed"
            item["speed"] = 0.0
            item["eta"] = None
            _active_downloads.pop(item["id"], None)
            _failed_downloads[item["id"]] = item
            _controls.pop(item["id"], None)

        record_status(item["url"], StatusEnum.Failed)
        print(f"❌ Download failed: {item['url']} - {e}")


def stop_worker():
    """Stop the worker thread."""
    global _worker_running
    _worker_running = False


async def flush_status_events(db) -> int:
    """
    Drain any pending (link, status) transitions into the DB.
    Returns the number of transitions processed. Separated from the loop so it
    is directly testable; db is an AsyncSession (or stub in tests).
    """
    from src.services.crud.utils import update_statuses

    with _status_events_lock:
        events = _status_events[:]
        if events:
            del _status_events[:]

    if not events:
        return 0

    for model in _DOWNLOAD_MODELS:
        await update_statuses(model, events, db=db)
    return len(events)


async def drain_status_events() -> None:
    """Background task: continuously persist terminal statuses to the DB."""
    from src.db.database import AsyncSessionLocal

    while True:
        try:
            async with AsyncSessionLocal() as db:
                await flush_status_events(db)
        except Exception as e:
            print(f"⚠️ Status drain failed: {e}")
        await asyncio.sleep(0.5)


async def recover_pending_downloads() -> int:
    """
    Re-enqueue every Pending link from the site tables so downloads survive a
    restart. Done/Failed rows are intentionally left alone.
    """
    from src.db.database import AsyncSessionLocal
    from src.services.crud.utils import fetch_pending_links

    recovered = 0
    async with AsyncSessionLocal() as db:
        for model in _DOWNLOAD_MODELS:
            pending = await fetch_pending_links(model, db=db)
            for link in pending:
                add_to_queue(link)
            recovered += len(pending)
    if recovered:
        print(f"♻️ Recovered {recovered} pending download(s) on startup.")
    return recovered


def pause_download(download_id: str) -> Optional[dict]:
    """Pause an actively downloading item in place. No-op elsewhere."""
    with _queue_lock:
        item = _active_downloads.get(download_id)
        if item is None:
            return None
        controls = _controls.get(download_id)
        if controls:
            controls["pause"].set()
        item["status"] = "paused"
        item["phase"] = "paused"
        return dict(item)


def resume_download(download_id: str) -> Optional[dict]:
    """
    Resume a paused download, or restart a stopped/failed/completed one
    from scratch. Queued items are returned unchanged.
    """
    with _queue_lock:
        # Resuming a paused item: clear the pause event in place.
        item = _active_downloads.get(download_id)
        if item is not None and item.get("status") == "paused":
            controls = _controls.get(download_id)
            if controls:
                controls["pause"].clear()
            item["status"] = "downloading"
            item["phase"] = "downloading"
            item["started_at"] = datetime.utcnow().isoformat() + "Z"
            item["_start_ts"] = time.monotonic()
            item.pop("error", None)
            return dict(item)

        # Restart a stopped/failed/completed download from scratch.
        item = (
            _stopped_downloads.pop(download_id, None)
            or _failed_downloads.pop(download_id, None)
            or _completed_downloads.pop(download_id, None)
        )
        if item is None:
            # Not in a restartable bucket — return whatever exists (in-flight
            # downloading, queued, or unknown) without re-acquiring the lock.
            for candidate in list(_download_queue) + list(_active_downloads.values()):
                if candidate["id"] == download_id:
                    return dict(candidate)
            return None

        item["status"] = "queued"
        item["phase"] = "queued"
        item["progress"] = 0.0
        item["bytes_downloaded"] = 0
        item["total_bytes"] = 0
        item["speed"] = 0.0
        item["eta"] = None
        item["error"] = None
        item["_start_ts"] = None
        item["started_at"] = None
        item["completed_at"] = None
        item["file_path"] = None
        # Reset controls for the fresh run.
        controls = _controls.setdefault(
            download_id, {"pause": threading.Event(), "cancel": threading.Event()}
        )
        controls["pause"].clear()
        controls["cancel"].clear()
        _download_queue.append(item)
        _copy = dict(item)

    _ensure_worker()
    return _copy


def stop_download(download_id: str) -> Optional[dict]:
    """
    Stop a download: cancel in-progress transfers, clean temp files,
    and move the item to the stopped bucket.
    """
    with _queue_lock:
        # Case 1: still queued (not started yet) -> remove from queue.
        for i, item in enumerate(_download_queue):
            if item["id"] == download_id:
                item = _download_queue.pop(i)
                item["status"] = "stopped"
                item["phase"] = "stopped"
                item["completed_at"] = datetime.utcnow().isoformat() + "Z"
                item["error"] = "Stopped by user"
                _controls.pop(download_id, None)
                _stopped_downloads[download_id] = item
                return dict(item)

        # Case 2: paused in active -> move straight to stopped.
        item = _active_downloads.get(download_id)
        if item is not None and item.get("status") == "paused":
            controls = _controls.get(download_id)
            if controls:
                controls["cancel"].set()
            del _active_downloads[download_id]
            item["status"] = "stopped"
            item["phase"] = "stopped"
            item["completed_at"] = datetime.utcnow().isoformat() + "Z"
            item["error"] = "Stopped by user"
            item["speed"] = 0.0
            item["eta"] = None
            _controls.pop(download_id, None)
            _stopped_downloads[download_id] = item
            return dict(item)

        # Case 3: actively downloading -> set cancel; worker finalizes.
        item = _active_downloads.get(download_id)
        if item is not None:
            controls = _controls.get(download_id)
            if controls:
                controls["cancel"].set()
            return dict(item)

    # Case 4: not found anywhere meaningful.
    for candidate in list(_download_queue) + list(_active_downloads.values()):
        if candidate["id"] == download_id:
            return dict(candidate)
    return None


def format_eta(seconds: Optional[float]) -> str:
    """Format ETA seconds into HH:MM:SS or MM:SS."""
    if seconds is None or seconds < 0:
        return "Unknown"
    hours, remainder = divmod(int(seconds), 3600)
    minutes, seconds = divmod(remainder, 60)
    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
    return f"{minutes:02d}:{seconds:02d}"


def create_download_dir(base_path: Optional[str] = None) -> str:
    """Create a dated download directory under base_path (defaults to ~/Downloads)."""
    if base_path is None:
        base_path = os.path.join(os.path.expanduser("~"), "Downloads")
    if not os.path.exists(base_path):
        os.makedirs(base_path)
    folder_name = datetime.now().strftime("%d_%B_%Y")
    today_dir = os.path.join(base_path, folder_name)
    if not os.path.exists(today_dir):
        os.makedirs(today_dir)
    return today_dir