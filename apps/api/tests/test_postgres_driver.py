import pytest
from sqlalchemy.ext.asyncio import create_async_engine


@pytest.mark.asyncio
async def test_postgresql_async_driver_is_available():
    engine = create_async_engine(
        "postgresql+asyncpg://user:password@localhost/capabilityos"
    )
    try:
        assert engine.dialect.driver == "asyncpg"
    finally:
        await engine.dispose()
