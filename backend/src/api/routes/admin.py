from collections.abc import Sequence
from typing import Annotated

from fastapi import APIRouter, Depends, Path

from src.api.dependencies import CurrentUser, UserServiceDep, require_admin
from src.api.schemas.user import UserResponse, UserRoleUpdate
from src.models import User


router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])
UserId = Annotated[int, Path(ge=1, le=2_147_483_647)]


@router.get("/users", response_model=list[UserResponse])
async def list_users(users: UserServiceDep) -> Sequence[User]:
    """Возвращает профили всех пользователей. Требует роль ADMIN."""
    return await users.list_all()


@router.put("/users/{user_id}/role", response_model=UserResponse)
async def update_user_role(
    user_id: UserId, data: UserRoleUpdate, actor: CurrentUser, users: UserServiceDep
) -> User:
    """Меняет роль другого пользователя. Новая роль действует со следующего запроса."""
    return await users.update_role(actor.id, user_id, data.role)
