import asyncio
from collections.abc import Sequence
from functools import lru_cache

from sqlalchemy.exc import IntegrityError

from src.core.security import hash_password, verify_password
from src.models import User
from src.services.errors import EmailAlreadyRegistered, InvalidCredentials
from src.utils.unit_of_work import UnitOfWork


@lru_cache
def _dummy_hash() -> str:
    return hash_password("dummy-password")


class UserService:
    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    async def register(self, email: str, password: str, name: str) -> User:
        email = email.lower()
        # bcrypt намеренно медленный: считаем в отдельном потоке, чтобы не блокировать event loop
        hashed_password = await asyncio.to_thread(hash_password, password)
        async with self._uow as uow:
            if await uow.users.get_by_email(email) is not None:
                raise EmailAlreadyRegistered
            user = User(email=email, hashed_password=hashed_password, name=name)
            uow.users.add(user)
            try:
                await uow.commit()
            except IntegrityError as error:  # одновременная регистрация того же email
                raise EmailAlreadyRegistered from error
        return user

    async def authenticate(self, email: str, password: str) -> User:
        async with self._uow as uow:
            user = await uow.users.get_by_email(email.lower())
        # Проверяем хеш и для несуществующего email, чтобы время ответа их не различало
        hashed_password = user.hashed_password if user else await asyncio.to_thread(_dummy_hash)
        password_matches = await asyncio.to_thread(verify_password, password, hashed_password)
        if user is None or not password_matches:
            raise InvalidCredentials
        return user

    async def get(self, user_id: int) -> User | None:
        async with self._uow as uow:
            return await uow.users.get(user_id)

    async def list_all(self) -> Sequence[User]:
        async with self._uow as uow:
            return await uow.users.list_all()
