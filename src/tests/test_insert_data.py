"""Tests for bulk insert dedupe (in-batch + DB duplicates)."""

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from src.db.database import Base
from src.models.base import StatusEnum
from src.models.milfnut import MilfNut
from src.services.crud.utils import insert_data


@pytest_asyncio.fixture
async def db_session(tmp_path):
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'crud.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(bind=engine, expire_on_commit=False)
    async with factory() as db:
        yield db
    await engine.dispose()


@pytest.mark.asyncio
async def test_insert_data_adds_new_urls(db_session):
    added, skipped, added_urls = await insert_data(
        ["https://milfnut.com/a", "https://milfnut.com/b"],
        model=MilfNut,
        status=StatusEnum.Pending,
        db=db_session,
    )
    assert added == 2
    assert skipped == 0
    assert set(added_urls) == {"https://milfnut.com/a", "https://milfnut.com/b"}


@pytest.mark.asyncio
async def test_insert_data_skips_existing_db_urls(db_session):
    await insert_data(
        ["https://milfnut.com/a"],
        model=MilfNut,
        status=StatusEnum.Pending,
        db=db_session,
    )
    added, skipped, added_urls = await insert_data(
        ["https://milfnut.com/a"],
        model=MilfNut,
        status=StatusEnum.Pending,
        db=db_session,
    )
    assert added == 0
    assert skipped == 1
    assert added_urls == []


@pytest.mark.asyncio
async def test_insert_data_dedupes_in_batch_without_integrity_error(db_session):
    added, skipped, added_urls = await insert_data(
        [
            "https://milfnut.com/a",
            "https://milfnut.com/a",
            "https://milfnut.com/b",
            "https://milfnut.com/a",
        ],
        model=MilfNut,
        status=StatusEnum.Pending,
        db=db_session,
    )
    assert added == 2
    assert skipped == 0
    assert set(added_urls) == {"https://milfnut.com/a", "https://milfnut.com/b"}
