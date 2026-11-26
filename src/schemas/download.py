# src/schemas/download.py - Pydantic schemas for download endpoints

from typing import List, Optional

from pydantic import BaseModel, Field


class AddDownloadPayload(BaseModel):
    url: str = Field(..., description="URL of the video to download")
    table_name: str = Field(
        default="downloads", description="Target site table (e.g., 'downloads')"
    )
    site: str = Field(
        default="milfnut", description="Site token (short prefix) for link extraction"
    )


class AddBulkDownloadPayload(BaseModel):
    urls: List[str] = Field(
        ..., description="List of video URLs to download"
    )
    table_name: str = Field(
        default="downloads", description="Target site table (e.g., 'downloads')"
    )
    site: str = Field(
        default="milfnut", description="Site token (short prefix) for link extraction"
    )


class DownloadItemResponse(BaseModel):
    id: str
    url: str
    title: str = ""
    status: str
    added_at: Optional[str] = None
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    file_path: Optional[str] = None
    error: Optional[str] = None
    progress: float = 0.0
    bytes_downloaded: int = 0
    total_bytes: int = 0
    speed: float = 0.0
    eta: Optional[str] = None
    phase: str = "queued"


class AddDownloadResponse(BaseModel):
    message: str
    download: DownloadItemResponse
    is_duplicate: bool = False


class AddBulkDownloadResponse(BaseModel):
    message: str
    added_count: int
    duplicate_count: int = 0
    downloads: List[DownloadItemResponse]


class QueueResponse(BaseModel):
    queued: List[DownloadItemResponse]
    active: List[DownloadItemResponse]
    completed: List[DownloadItemResponse]
    failed: List[DownloadItemResponse]
    stopped: List[DownloadItemResponse] = []
    active_limit: int
