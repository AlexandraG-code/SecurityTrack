from types import TracebackType
from typing import Self

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.repositories.task_repo import TaskRepository
from src.repositories.user_repo import UserRepository


class UnitOfWork:
    """Открывает общую сессию для репозиториев и фиксирует изменения через commit()."""

    users: UserRepository
    tasks: TaskRepository

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def __aenter__(self) -> Self:
        self._session = self._session_factory()
        self.users = UserRepository(self._session)
        self.tasks = TaskRepository(self._session)
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        """Закрывает сессию, откатывая изменения текущей незавершённой транзакции."""
        await self._session.close()

    async def commit(self) -> None:
        await self._session.commit()
