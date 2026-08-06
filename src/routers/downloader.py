# src/routers/downloader.py - FastAPI router for download queue management

from fastapi import APIRouter, HTTPException, Path

from src.core.config import get_active_download_limit
from src.schemas.download import (
    AddBulkDownloadPayload,
    AddBulkDownloadResponse,
    AddDownloadPayload,
    AddDownloadResponse,
    DownloadItemResponse,
    QueueResponse,
)
from src.services.downloader.core import (
    add_bulk_to_queue,
    add_to_queue,
    get_active_downloads,
    get_completed_downloads,
    get_download,
    get_failed_downloads,
    get_queue,
    get_stopped_downloads,
    pause_download,
    resume_download,
    stop_download,
)

router = APIRouter(prefix="/downloader", tags=["downloader"])


def _to_response(item: dict) -> DownloadItemResponse:
    """Convert internal dict to response schema."""
    return DownloadItemResponse(
        id=item["id"],
        url=item["url"],
        title=item.get("title", ""),
        status=item["status"],
        added_at=item.get("added_at"),
        started_at=item.get("started_at"),
        completed_at=item.get("completed_at"),
        file_path=item.get("file_path"),
        error=item.get("error"),
        progress=item.get("progress", 0.0),
        bytes_downloaded=item.get("bytes_downloaded", 0),
        total_bytes=item.get("total_bytes", 0),
        speed=item.get("speed", 0.0),
        eta=item.get("eta"),
        phase=item.get("phase", "queued"),
    )


@router.post("/add", response_model=AddDownloadResponse, status_code=202)
async def add_download(payload: AddDownloadPayload):
    """
    Add a single URL to the download queue.
    Extracts the best-quality download link and queues it.
    """
    url = payload.url.strip()
    if not url:
        raise HTTPException(status_code=400, detail="URL cannot be empty")

    item = add_to_queue(url)
    return AddDownloadResponse(
        message=f"URL added to download queue: {url}",
        download=_to_response(item),
    )


@router.post("/add-bulk", response_model=AddBulkDownloadResponse, status_code=202)
async def add_bulk_downloads(payload: AddBulkDownloadPayload):
    """
    Add multiple URLs to the download queue.
    Each URL is extracted for its best-quality link and queued.
    """
    urls = [u.strip() for u in payload.urls if u.strip()]
    if not urls:
        raise HTTPException(status_code=400, detail="No valid URLs provided")

    items = add_bulk_to_queue(urls)
    return AddBulkDownloadResponse(
        message=f"Added {len(items)} URLs to download queue",
        added_count=len(items),
        downloads=[_to_response(item) for item in items],
    )


@router.get("/queue", response_model=QueueResponse, status_code=200)
async def get_download_queue():
    """
    Get the current download queue status.
    Shows queued, active, completed, and failed downloads.
    """
    return QueueResponse(
        queued=[_to_response(item) for item in get_queue()],
        active=[_to_response(item) for item in get_active_downloads()],
        completed=[_to_response(item) for item in get_completed_downloads()],
        failed=[_to_response(item) for item in get_failed_downloads()],
        stopped=[_to_response(item) for item in get_stopped_downloads()],
        active_limit=get_active_download_limit(),
    )


def _require_item(download_id: str) -> dict:
    """Return the download item or raise 404."""
    item = get_download(download_id)
    if not item:
        raise HTTPException(status_code=404, detail="Download ID not found")
    return item


@router.post("/{download_id}/pause", response_model=DownloadItemResponse, status_code=200)
async def pause_download_endpoint(
    download_id: str = Path(..., description="Download ID to pause")
):
    """Pause an actively downloading item in place."""
    _require_item(download_id)
    item = pause_download(download_id)
    if item is None:
        raise HTTPException(status_code=409, detail="Download is not active")
    return _to_response(item)


@router.post("/{download_id}/resume", response_model=DownloadItemResponse, status_code=200)
async def resume_download_endpoint(
    download_id: str = Path(..., description="Download ID to resume")
):
    """Resume a paused download, or restart a stopped/failed one."""
    _require_item(download_id)
    item = resume_download(download_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Download ID not found")
    return _to_response(item)


@router.post("/{download_id}/stop", response_model=DownloadItemResponse, status_code=200)
async def stop_download_endpoint(
    download_id: str = Path(..., description="Download ID to stop")
):
    """Stop a download, clean temp files, and move it to the stopped bucket."""
    _require_item(download_id)
    item = stop_download(download_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Download ID not found")
    return _to_response(item)


@router.get("/status/{download_id}", response_model=DownloadItemResponse, status_code=200)
async def get_download_status(
    download_id: str = Path(..., description="Download ID to check")
):
    """Check the status of a specific download."""
    item = get_download(download_id)
    if not item:
        raise HTTPException(status_code=404, detail="Download ID not found")
    return _to_response(item)
