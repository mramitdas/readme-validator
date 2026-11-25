# src/routers/config.py - FastAPI router for runtime configuration

from pathlib import Path
from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.database import get_db
from src.services.settings import (
    effective_settings,
    reset_setting_value,
    update_settings,
)

router = APIRouter(prefix="/config", tags=["config"])


class ConfigItem(BaseModel):
    key: str
    value: str
    default: str
    type: str
    group: str
    min: int | None = None
    max: int | None = None
    step: int | None = None
    unit: str | None = None
    requires_restart: bool
    label: str


class ConfigResponse(BaseModel):
    settings: list[ConfigItem]


class ConfigUpdatePayload(BaseModel):
    settings: Dict[str, Any]


@router.get("", response_model=ConfigResponse, status_code=200)
async def get_config(db: AsyncSession = Depends(get_db)):
    """Get all effective settings."""
    items = await effective_settings(db)
    return ConfigResponse(
        settings=[ConfigItem(**item) for item in items]
    )


@router.put("", response_model=ConfigResponse, status_code=200)
async def update_config(
    payload: ConfigUpdatePayload, db: AsyncSession = Depends(get_db)
):
    """Validate and persist setting overrides, applied live."""
    items = await update_settings(db, payload.settings)
    return ConfigResponse(
        settings=[ConfigItem(**item) for item in items]
    )


@router.delete("/{key}", response_model=ConfigResponse, status_code=200)
async def reset_config(key: str, db: AsyncSession = Depends(get_db)):
    """Remove a persisted override so the env/default applies again."""
    removed = await reset_setting_value(db, key)
    if not removed:
        raise HTTPException(
            status_code=404, detail="Setting not found or no override persisted"
        )
    items = await effective_settings(db)
    return ConfigResponse(
        settings=[ConfigItem(**item) for item in items]
    )


class DirListing(BaseModel):
    path: str
    parent: str
    dirs: list[str]


@router.get("/dirs", response_model=DirListing, status_code=200)
async def list_dirs(path: str = "~"):
    """List the subdirectories of `path` so the UI can pick a download folder.

    A missing or non-directory path resolves to its nearest existing ancestor,
    so the browser still opens somewhere sensible for a not-yet-created folder.
    """
    resolved = Path(path).expanduser().resolve()
    while not resolved.is_dir() and resolved.parent != resolved:
        resolved = resolved.parent
    try:
        entries = sorted(
            entry
            for entry in resolved.iterdir()
            if entry.is_dir() and not entry.name.startswith(".")
        )
    except OSError as exc:
        raise HTTPException(
            status_code=400, detail=f"Cannot read {resolved}: {exc}"
        ) from exc
    return DirListing(
        path=str(resolved),
        parent=str(resolved.parent),
        dirs=[str(entry) for entry in entries],
    )
