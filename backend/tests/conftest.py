import os
from collections.abc import AsyncIterator, Iterator

import pytest
from alembic.config import Config
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from testcontainers.postgres import PostgresContainer

from alembic import command
from src.core.config import get_settings
from src.core.database import get_engine, get_session_factory
from src.main import app

os.environ["JWT_SECRET"] = "test-secret-that-is-long-enough-for-hs256"
os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://unused:unused@localhost/unused")


def _reset_caches() -> None:
    get_settings.cache_clear()
    get_engine.cache_clear()
    get_session_factory.cache_clear()


@pytest.fixture(scope="session")
def database_url() -> Iterator[str]:
    """PostgreSQL в контейнере; схема создаётся теми же миграциями, что и в проде."""
    with PostgresContainer("postgres:17-alpine", driver="asyncpg") as postgres:
        url = postgres.get_connection_url()
        config = Config("alembic.ini")
        config.set_main_option("sqlalchemy.url", url)
        command.upgrade(config, "head")
        yield url


@pytest.fixture
async def async_client(database_url: str) -> AsyncIterator[AsyncClient]:
    os.environ["DATABASE_URL"] = database_url
    _reset_caches()
    engine = get_engine()
    async with engine.begin() as connection:
        await connection.execute(text("TRUNCATE users, tasks RESTART IDENTITY CASCADE"))
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client
    await engine.dispose()
    _reset_caches()


@pytest.fixture
def user_data() -> dict[str, str]:
    return {"email": "user@example.com", "password": "secure123", "name": "Иван Иванов"}


@pytest.fixture
async def auth_token(async_client: AsyncClient, user_data: dict[str, str]) -> str:
    await async_client.post("/auth/register", json=user_data)
    response = await async_client.post(
        "/auth/login", json={"email": user_data["email"], "password": user_data["password"]}
    )
    return response.json()["access_token"]
