from collections.abc import Sequence

from fastapi import APIRouter, Depends

from src.api.dependencies import UserServiceDep, require_admin
from src.api.schemas.user import UserResponse
from src.models import User


router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])


@router.get("/users", response_model=list[UserResponse])
async def list_users(users: UserServiceDep) -> Sequence[User]:
    return await users.list_all()
