"""Tests for the folder-browsing endpoint used by the download-dir picker."""

from pathlib import Path

import pytest

from src.routers.config import list_dirs


@pytest.mark.asyncio
async def test_dir_listing_returns_path_parent_and_subdirectories(tmp_path):
    (tmp_path / "alpha").mkdir()
    (tmp_path / "beta").mkdir()
    (tmp_path / ".hidden").mkdir()
    (tmp_path / "note.txt").write_text("x")

    listing = await list_dirs(str(tmp_path))

    resolved = tmp_path.resolve()
    assert listing.path == str(resolved)
    assert listing.parent == str(resolved.parent)
    assert [Path(d).name for d in listing.dirs] == ["alpha", "beta"]


@pytest.mark.asyncio
async def test_missing_path_falls_back_to_nearest_existing_ancestor(tmp_path):
    missing = tmp_path / "not" / "created" / "yet"

    listing = await list_dirs(str(missing))

    assert listing.path == str(tmp_path.resolve())


@pytest.mark.asyncio
async def test_home_path_is_expanded(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    (tmp_path / "Downloads").mkdir()

    listing = await list_dirs("~")

    assert listing.path == str(tmp_path.resolve())
    assert [Path(d).name for d in listing.dirs] == ["Downloads"]
