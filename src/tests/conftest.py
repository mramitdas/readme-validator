import asyncio

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.db.database import get_db
from src.routers.downloader import router as downloader_router


class StubSession:
    """Minimal stand-in for an async DB session used only by mocked helpers."""

    async def execute(self, *args, **kwargs):
        raise NotImplementedError("Should be mocked in tests")
        yield  # pragma: no cover


@pytest.fixture
def app():
    application = FastAPI()
    application.include_router(downloader_router)

    async def override_get_db():
        yield StubSession()

    application.dependency_overrides[get_db] = override_get_db
    return application


@pytest.fixture
def client(app):
    with TestClient(app) as test_client:
        yield test_client