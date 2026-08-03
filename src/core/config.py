# src/core/config.py - Configuration for SwiftGrab

import os
from pathlib import Path

from dotenv import load_dotenv

# Load .env file if it exists
load_dotenv()

# Download settings
DOWNLOAD_DIR = os.getenv("DOWNLOAD_DIR", str(Path.home() / "Downloads" / "SwiftGrab"))
ACTIVE_DOWNLOAD_LIMIT = int(os.getenv("ACTIVE_DOWNLOAD_LIMIT", "2"))
PARALLEL_SEGMENTS = int(os.getenv("PARALLEL_SEGMENTS", "16"))
CRAWLER_MAX_PAGES = int(os.getenv("CRAWLER_MAX_PAGES", "10"))
CRAWLER_MAX_URLS = int(os.getenv("CRAWLER_MAX_URLS", "100"))

# Request settings
REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "15"))
USER_AGENT = os.getenv(
    "USER_AGENT",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
)
