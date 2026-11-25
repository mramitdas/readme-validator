# src/routers/config.py - FastAPI router for runtime configuration

import asyncio
import os
import sys
from pathlib import Path
from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, Request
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


_PICKER_PROMPT = "Choose the SwiftGrab download folder"
_PICKER_TIMEOUT = 300
_picker_lock = asyncio.Lock()
_LOOPBACK_HOSTS = {"127.0.0.1", "::1", "::ffff:127.0.0.1", "localhost"}


def _is_loopback(host: str | None) -> bool:
    return host in _LOOPBACK_HOSTS


def picker_command() -> list[str] | None:
    """The OS command that opens a native folder chooser, or None if unavailable."""
    if sys.platform == "darwin":
        script = f'POSIX path of (choose folder with prompt "{_PICKER_PROMPT}")'
        return ["osascript", "-e", script]
    if sys.platform.startswith("linux"):
        if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
            return None
        return [
            "zenity",
            "--file-selection",
            "--directory",
            f"--title={_PICKER_PROMPT}",
        ]
    if sys.platform == "win32":
        # shortcut: Windows PowerShell only; PowerShell 7 may need -STA for the dialog
        script = (
            "Add-Type -AssemblyName System.Windows.Forms;"
            "$d=New-Object System.Windows.Forms.FolderBrowserDialog;"
            f"$d.Description='{_PICKER_PROMPT}';"
            "if($d.ShowDialog() -eq 'OK'){Write-Output $d.SelectedPath}"
        )
        return ["powershell", "-NoProfile", "-Command", script]
    return None


class PickedFolder(BaseModel):
    path: str | None = None


@router.post("/pick-folder", response_model=PickedFolder, status_code=200)
async def pick_folder(request: Request):
    """Open the OS folder chooser on the local machine and return its path.

    Only meaningful when the browser and backend share a machine (loopback):
    in Docker or over the network there is no dialog to show, so the UI falls
    back to the /dirs navigator.
    """
    if not _is_loopback(request.client.host if request.client else None):
        raise HTTPException(
            status_code=403, detail="Native folder picker is only available locally"
        )
    command = picker_command()
    if command is None:
        raise HTTPException(
            status_code=501, detail="No native folder picker on this platform"
        )
    async with _picker_lock:
        try:
            proc = await asyncio.create_subprocess_exec(
                *command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
        except FileNotFoundError as exc:
            raise HTTPException(
                status_code=501, detail="Native folder picker is not installed"
            ) from exc
        try:
            stdout, stderr = await asyncio.wait_for(
                proc.communicate(), timeout=_PICKER_TIMEOUT
            )
        except asyncio.TimeoutError:
            proc.kill()
            await proc.wait()
            raise HTTPException(status_code=504, detail="Folder picker timed out")
    if proc.returncode != 0:
        message = stderr.decode(errors="replace")
        cancelled = "cancel" in message.lower() or "(-128)" in message
        if sys.platform == "darwin" and not cancelled:
            raise HTTPException(status_code=501, detail="Native folder picker failed")
        return PickedFolder(path=None)
    chosen = stdout.decode(errors="replace").strip()
    if not chosen:
        return PickedFolder(path=None)
    return PickedFolder(path=str(Path(chosen)))
