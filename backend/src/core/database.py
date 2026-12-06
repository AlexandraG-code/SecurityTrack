from functools import lru_cache

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from src.core.config import get_settings


@lru_cache
def get_engine() -> AsyncEngine:
    """Создаёт общий асинхронный пул с проверкой соединений перед выдачей."""
    return create_async_engine(get_settings().database_url, pool_pre_ping=True)


@lru_cache
def get_session_factory() -> async_sessionmaker[AsyncSession]:
    """Создаёт фабрику сессий, сохраняющих загруженные атрибуты после commit."""
    return async_sessionmaker(get_engine(), expire_on_commit=False)
