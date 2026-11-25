"""Tests for the persisted runtime-settings store.

The upsert relies on SQLite's INSERT .. ON CONFLICT, which is only available
on the dialect-specific insert construct. Using the generic one raises
AttributeError at runtime, so this exercises the real code path against a real
SQLite database rather than a stub.
"""

import asyncio

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from src.core.config import SETTINGS, reset_setting, segments_for_downloads
from src.db.database import Base
from src.models.setting import AppSetting
from src.services.settings import load_all, reset_setting_value, update_settings


def test_every_default_lands_on_its_step_grid():
    """A slider snaps to the nearest grid point, so min must sit on the grid.

    Otherwise the stored default is not reachable and the first drag nudges
    the value to a different number.
    """
    for key, meta in SETTINGS.items():
        if meta["type"] != "int":
            continue
        minimum = meta["min"]
        step = meta["step"]
        for value in (meta["default"],):
            offset = (int(value) - minimum) % step
            assert offset == 0, f"{key}: default {value} is off the {step}-grid from {minimum}"


def test_segments_for_downloads_splits_the_connection_cap():
    # The cap is divided across the files running at once, then the
    # per-file segment setting caps it further.
    assert segments_for_downloads(32, 64, 8) == 8
    assert segments_for_downloads(32, 64, 1) == 32
    assert segments_for_downloads(32, 64, 2) == 32
    assert segments_for_downloads(16, 64, 8) == 8
    assert segments_for_downloads(1, 1, 4) == 1


@pytest_asyncio.fixture
async def session(tmp_path):
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'settings.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(bind=engine, expire_on_commit=False)
    async with factory() as db:
        yield db
    await engine.dispose()


@pytest.mark.asyncio
async def test_update_settings_inserts_then_updates(session):
    await update_settings(session, {"REQUEST_TIMEOUT": "42"})
    assert await load_all(session) == {"REQUEST_TIMEOUT": "42"}

    # Second call must hit the ON CONFLICT path and update in place.
    await update_settings(session, {"REQUEST_TIMEOUT": "7"})
    rows = await load_all(session)
    assert rows == {"REQUEST_TIMEOUT": "7"}

    result = await session.execute(AppSetting.__table__.select())
    assert len(result.fetchall()) == 1

    reset_setting("REQUEST_TIMEOUT")


@pytest.mark.asyncio
async def test_update_settings_ignores_unknown_and_invalid(session):
    await update_settings(session, {"NOT_A_SETTING": "1", "REQUEST_TIMEOUT": "0"})
    assert await load_all(session) == {}

    reset_setting("REQUEST_TIMEOUT")


@pytest.mark.asyncio
async def test_reset_setting_value_removes_override(session):
    await update_settings(session, {"REQUEST_TIMEOUT": "42"})
    assert await reset_setting_value(session, "REQUEST_TIMEOUT") is True
    assert await load_all(session) == {}
    assert await reset_setting_value(session, "REQUEST_TIMEOUT") is False


@pytest.mark.asyncio
async def test_locked_setting_cannot_be_overridden(session):
    from src.core.config import get_setting

    before = get_setting("DATABASE_URL")
    await update_settings(session, {"DATABASE_URL": "sqlite+aiosqlite:///elsewhere.db"})
    assert await load_all(session) == {}
    assert get_setting("DATABASE_URL") == before
