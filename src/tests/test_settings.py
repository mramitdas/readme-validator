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

from src.core.config import reset_setting
from src.db.database import Base
from src.models.setting import AppSetting
from src.services.settings import load_all, reset_setting_value, update_settings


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
