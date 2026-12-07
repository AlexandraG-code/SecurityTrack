from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import User


class UserRepository:
    """Читает и сохраняет записи пользователей в сессии UnitOfWork."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, user_id: int, *, lock: bool = False) -> User | None:
        """Читает профиль с блокировкой строки при изменении роли."""
        return await self._session.get(User, user_id, with_for_update=lock)

    async def get_by_email(self, email: str) -> User | None:
        """Ищет запись по email, нормализованному сервисом пользователей."""
        return await self._session.scalar(select(User).where(User.email == email))

    async def list_all(self) -> Sequence[User]:
        return (await self._session.scalars(select(User).order_by(User.id))).all()

    def add(self, user: User) -> None:
        self._session.add(user)

    async def add_if_missing(self, user: User) -> None:
        """Добавляет пользователя, если email ещё свободен, в том числе при параллельном запуске."""
        statement = insert(User).values(
            email=user.email,
            hashed_password=user.hashed_password,
            name=user.name,
            role=user.role,
        ).on_conflict_do_nothing(index_elements=[User.email])
        await self._session.execute(statement)
