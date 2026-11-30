from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from src.core.config import get_settings
from src.core.database import get_engine


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    get_settings()  # без обязательных настроек сервис не должен стартовать
    yield
    await get_engine().dispose()


app = FastAPI(
    title="SecurityTrack",
    description="Трекер устранения уязвимостей",
    version="0.1.0",
    lifespan=lifespan,
)


@app.get("/health", tags=["service"])
async def health() -> dict[str, str]:
    return {"status": "ok"}
