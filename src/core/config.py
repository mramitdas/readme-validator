# src/core/config.py - Configuration for SwiftGrab
#
# Settings come from (highest priority first):
#   1. Persisted runtime overrides (AppSetting table, loaded at startup / on save)
#   2. Environment variables (or .env file)
#   3. Hard-coded defaults
#
# All consumers should read via the get_* functions below so that runtime
# updates take effect without a server restart.

import os
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv

from src.db.database import SQLALCHEMY_DATABASE_URL

# Load .env file if it exists
load_dotenv()

# --- Setting registry -----------------------------------------------------
# Describes every setting exposed through /api/v1/config.
#   key: env var name
#   type: value type used for validation
#   requires_restart: True if the change only takes effect on the next boot
#   default: fallback used when no env var and no DB override exist
#   label: human-readable name shown in the UI

_DOWNLOAD_DIR_DEFAULT = str(Path.home() / "Downloads" / "SwiftGrab")
_USER_AGENT_DEFAULT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)

SETTINGS: Dict[str, Dict[str, Any]] = {
    "DOWNLOAD_DIR": {
        "type": "str",
        "group": "storage",
        "requires_restart": False,
        "default": os.getenv("DOWNLOAD_DIR", _DOWNLOAD_DIR_DEFAULT),
        "label": "Download directory",
    },
    "ACTIVE_DOWNLOAD_LIMIT": {
        "type": "int",
        "group": "performance",
        "min": 1,
        "step": 1,
        "max": 32,
        "unit": "files",
        "requires_restart": False,
        "default": os.getenv("ACTIVE_DOWNLOAD_LIMIT", "2"),
        "label": "Active download limit",
    },
    "PARALLEL_SEGMENTS": {
        "type": "int",
        "group": "performance",
        "min": 4,
        "step": 4,
        "max": 64,
        "unit": "segments",
        "requires_restart": False,
        "default": os.getenv("PARALLEL_SEGMENTS", "16"),
        "label": "Parallel segments",
    },
    "MAX_CONCURRENT_CONNECTIONS": {
        "type": "int",
        "group": "performance",
        "min": 8,
        "step": 8,
        "max": 256,
        "unit": "sockets",
        "requires_restart": False,
        "default": os.getenv("MAX_CONCURRENT_CONNECTIONS", "64"),
        "label": "Max concurrent connections",
    },
    "REQUEST_TIMEOUT": {
        "type": "int",
        "group": "network",
        "min": 5,
        "step": 5,
        "max": 120,
        "unit": "s",
        "requires_restart": False,
        "default": os.getenv("REQUEST_TIMEOUT", "15"),
        "label": "Request timeout (s)",
    },
    "USER_AGENT": {
        "type": "str",
        "group": "network",
        "requires_restart": False,
        "default": os.getenv("USER_AGENT", _USER_AGENT_DEFAULT),
        "label": "User agent",
    },
    "CRAWLER_MAX_PAGES": {
        "type": "int",
        "group": "crawler",
        "min": 5,
        "step": 5,
        "max": 100,
        "unit": "pages",
        "requires_restart": False,
        "default": os.getenv("CRAWLER_MAX_PAGES", "20"),
        "label": "Crawler max pages",
    },
    "CRAWLER_MAX_URLS": {
        "type": "int",
        "group": "crawler",
        "min": 10,
        "step": 10,
        "max": 1000,
        "unit": "urls",
        "requires_restart": False,
        "default": os.getenv("CRAWLER_MAX_URLS", "100"),
        "label": "Crawler max URLs",
    },
    # Locked: the database lives at a fixed path in the user's home directory
    # (src/db/database.py) and is only overridable through the environment, so
    # this entry exists only to surface the URI read-only in the UI.
    "DATABASE_URL": {
        "type": "str",
        "group": "advanced",
        "requires_restart": True,
        "locked": True,
        "default": SQLALCHEMY_DATABASE_URL,
        "label": "Database URL",
    },
}

# --- Runtime store ---------------------------------------------------------
# Persisted DB overrides, keyed by setting key. Applied on top of defaults.

_store: Dict[str, str] = {}
_store_lock = threading.Lock()


def _default(key: str) -> str:
    return str(SETTINGS[key]["default"])


def get_setting(key: str) -> str:
    """Return the effective value for a setting key."""
    with _store_lock:
        return _store.get(key, _default(key))


def get_all_settings() -> List[Dict[str, Any]]:
    """Return effective settings (DB overrides applied on top of defaults)."""
    result = []
    for key, meta in SETTINGS.items():
        result.append(
            {
                "key": key,
                "value": get_setting(key),
                "default": _default(key),
                "type": meta["type"],
                "group": meta.get("group", "other"),
                "min": meta.get("min"),
                "max": meta.get("max"),
                "step": meta.get("step"),
                "unit": meta.get("unit"),
                "requires_restart": meta["requires_restart"],
                "label": meta["label"],
            }
        )
    return result


def segments_for_downloads(segments: int, connection_cap: int, active: int) -> int:
    """Segment workers one download may use.

    The global connection cap is split across the downloads running at the
    same time, then the per-file segment setting caps it further.
    """
    per_download = max(1, connection_cap // max(1, active))
    return max(1, min(segments, per_download))


def apply_settings(overrides: Dict[str, str]) -> None:
    """Merge persisted overrides into the runtime store (live update)."""
    with _store_lock:
        for key, value in overrides.items():
            if key in SETTINGS:
                _store[key] = str(value)


def reset_setting(key: str) -> bool:
    """Drop a runtime override so the env/default takes effect again."""
    with _store_lock:
        if key not in SETTINGS:
            return False
        _store.pop(key, None)
        return True


def validate_setting(key: str, value: str) -> bool:
    """Validate a value against a setting's declared type."""
    meta = SETTINGS.get(key)
    if meta is None:
        return False
    # Locked settings surface read-only and can't be changed through the API.
    if meta.get("locked"):
        return False
    if meta["type"] == "int":
        try:
            parsed = int(value)
        except (TypeError, ValueError):
            return False
        minimum = meta.get("min")
        if minimum is not None and parsed < minimum:
            return False
    elif meta["type"] == "str":
        # Non-empty strings for keys that drive filesystem/URL paths.
        if not str(value).strip():
            return False
    return True


# --- Typed accessors (consumers use these) --------------------------------
# Fall back to the registry defaults so these are always defined.

def get_download_dir() -> str:
    return os.path.expanduser(get_setting("DOWNLOAD_DIR"))


def get_active_download_limit() -> int:
    return int(get_setting("ACTIVE_DOWNLOAD_LIMIT"))


def get_parallel_segments() -> int:
    return int(get_setting("PARALLEL_SEGMENTS"))


def get_max_concurrent_connections() -> int:
    return int(get_setting("MAX_CONCURRENT_CONNECTIONS"))


def get_crawler_max_pages() -> int:
    return int(get_setting("CRAWLER_MAX_PAGES"))


def get_crawler_max_urls() -> int:
    return int(get_setting("CRAWLER_MAX_URLS"))


def get_request_timeout() -> int:
    return int(get_setting("REQUEST_TIMEOUT"))


def get_user_agent() -> str:
    return get_setting("USER_AGENT")


# --- Backwards-compatible module-level constants --------------------------
# Kept so existing imports keep working; they reflect the effective values at
# import time. New code should prefer the get_* accessors.

DOWNLOAD_DIR = get_download_dir()
ACTIVE_DOWNLOAD_LIMIT = get_active_download_limit()
PARALLEL_SEGMENTS = get_parallel_segments()
CRAWLER_MAX_PAGES = get_crawler_max_pages()
CRAWLER_MAX_URLS = get_crawler_max_urls()
REQUEST_TIMEOUT = get_request_timeout()
USER_AGENT = get_user_agent()
