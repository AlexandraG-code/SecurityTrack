import asyncio
from collections.abc import Sequence
from functools import lru_cache

from sqlalchemy.exc import IntegrityError

from src.core.security import MAX_PASSWORD_BYTES, hash_password, verify_password
from src.models import Role, User
from src.services.errors import (
    EmailAlreadyRegistered,
    InvalidCredentials,
    OwnRoleChange,
    UserNotFound,
)
from src.utils.unit_of_work import UnitOfWork


@lru_cache
def _dummy_hash() -> str:
    """Готовит хеш для проверки пароля при неизвестном email."""
    return hash_password("dummy-password")


class UserService:
    """Управляет учётными записями, проверкой паролей и ролями."""

    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    async def ensure_bootstrap_admin(self, email: str | None, password: str) -> None:
        """Создаёт администратора из настроек развёртывания, сохраняя существующие аккаунты."""
        if not email and not password:
            return
        if not email or not password:
            raise RuntimeError("Задайте одновременно BOOTSTRAP_ADMIN_EMAIL и BOOTSTRAP_ADMIN_PASSWORD.")
        if len(password) < 8 or len(password.encode()) > MAX_PASSWORD_BYTES:
            raise RuntimeError("Пароль первого администратора должен содержать от 8 символов и до 72 байт.")

        email = email.lower()
        async with self._uow as uow:
            user = await uow.users.get_by_email(email)
            if user is None:
                hashed_password = await asyncio.to_thread(hash_password, password)
                await uow.users.add_if_missing(
                    User(email=email, hashed_password=hashed_password, name="Администратор", role=Role.ADMIN)
                )
                user = await uow.users.get_by_email(email)
            if user is None or user.role != Role.ADMIN:
                raise RuntimeError("Email первого администратора занят. Укажите свободный email.")
            await uow.commit()

    async def register(self, email: str, password: str, name: str) -> User:
        """Регистрирует пользователя и сообщает о занятом email через EmailAlreadyRegistered."""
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
        """Возвращает пользователя или возбуждает InvalidCredentials при неудачном входе."""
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

    async def update_role(self, actor_id: int, user_id: int, role: Role) -> User:
        """Сохраняет новую роль другого пользователя в транзакции."""
        if actor_id == user_id:
            raise OwnRoleChange

        async with self._uow as uow:
            user = await uow.users.get(user_id, lock=True)
            if user is None:
                raise UserNotFound
            user.role = role
            await uow.commit()
        return user
