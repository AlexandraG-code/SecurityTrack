from functools import partial
from typing import Annotated

from fastapi import BackgroundTasks, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from src.core.database import get_session_factory
from src.core.notifications import enqueue_task_created_email
from src.core.security import decode_access_token
from src.models import Role, User
from src.services.task_service import TaskService
from src.services.user_service import UserService
from src.utils.unit_of_work import UnitOfWork

bearer = HTTPBearer(auto_error=False)


def get_uow() -> UnitOfWork:
    """Создаёт объект для управления сессиями и транзакциями запроса."""
    return UnitOfWork(get_session_factory())


def get_user_service(uow: Annotated[UnitOfWork, Depends(get_uow)]) -> UserService:
    return UserService(uow)


UserServiceDep = Annotated[UserService, Depends(get_user_service)]


def get_task_service(
    uow: Annotated[UnitOfWork, Depends(get_uow)], background_tasks: BackgroundTasks
) -> TaskService:
    """Подключает публикацию уведомления после отправки ответа API."""
    notify = partial(background_tasks.add_task, enqueue_task_created_email)
    return TaskService(uow, notify)


TaskServiceDep = Annotated[TaskService, Depends(get_task_service)]


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    users: UserServiceDep,
) -> User:
    """Проверяет Bearer-токен и загружает актуальную учётную запись."""
    user_id = decode_access_token(credentials.credentials) if credentials else None
    user = await users.get(user_id) if user_id is not None else None
    if user is None:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            detail="Требуется действительный токен",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


async def require_admin(user: CurrentUser) -> User:
    """Проверяет роль пользователя и возвращает HTTP 403 при отказе в доступе."""
    if user.role != Role.ADMIN:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Недостаточно прав")
    return user
