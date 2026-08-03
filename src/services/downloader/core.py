# services/downloader/core.py - Generic download infrastructure (queue, status, utils)
# Incestflix-specific download logic was removed; site-specific downloaders
# should extend this infrastructure or be placed in separate modules.

import os
import multiprocessing as mp
from datetime import datetime
from typing import Optional

# Process-safe globals (use Manager for sharing)
mp_manager = mp.Manager()
download_queue = mp_manager.Queue()  # Process-safe queue
download_status = mp_manager.dict()  # Process-safe dict for status
MAX_CONCURRENT_DOWNLOADS = mp.cpu_count() // 2 or 2  # Dynamic: half cores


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
