from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from src.api.errors import register_error_handlers
from src.api.routes import admin, auth, tasks
from src.core.config import get_settings
from src.core.database import get_engine, get_session_factory
from src.services.user_service import UserService
from src.utils.unit_of_work import UnitOfWork


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Проверяет конфигурацию при старте и освобождает пул соединений при остановке."""
    settings = get_settings()
    try:
        await UserService(UnitOfWork(get_session_factory())).ensure_bootstrap_admin(
            settings.bootstrap_admin_email, settings.bootstrap_admin_password.get_secret_value()
        )
        yield
    finally:
        await get_engine().dispose()


app = FastAPI(
    title="SecurityTrack",
    description="Трекер устранения уязвимостей",
    version="0.1.0",
    lifespan=lifespan,
)
register_error_handlers(app)
app.include_router(auth.router)
app.include_router(tasks.router)
app.include_router(admin.router)


@app.get("/health", tags=["service"])
async def health() -> dict[str, str]:
    """Подтверждает, что HTTP-приложение отвечает."""
    return {"status": "ok"}
