from __future__ import annotations

import asyncio

import pytest
from app.core.config import settings
from app.core.rate_limit import _rate_limiter
from app.database.init_db import drop_database, initialize_database
from app.main import app
from fastapi.testclient import TestClient

settings.JWT_SECRET_KEY = "test-only-jwt-signing-secret-not-for-production"


@pytest.fixture(scope="session", autouse=True)
def init_test_db():
    async def setup_and_teardown():
        await drop_database()
        await initialize_database()
    asyncio.run(setup_and_teardown())


@pytest.fixture(autouse=True)
def reset_rate_limiter():
    _rate_limiter._requests.clear()
    yield
    _rate_limiter._requests.clear()


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client
