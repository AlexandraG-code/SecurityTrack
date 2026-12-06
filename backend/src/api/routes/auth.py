from fastapi import APIRouter, status

from src.api.dependencies import CurrentUser, UserServiceDep
from src.api.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from src.api.schemas.user import UserResponse
from src.core.security import create_access_token
from src.models import User

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(data: RegisterRequest, users: UserServiceDep) -> User:
    """Создаёт учётную запись с ролью USER и возвращает её профиль."""
    return await users.register(data.email, data.password, data.name)


@router.post("/login", response_model=TokenResponse)
async def login(data: LoginRequest, users: UserServiceDep) -> TokenResponse:
    """Проверяет учётные данные и выдаёт JWT для заголовка Authorization."""
    user = await users.authenticate(data.email, data.password)
    return TokenResponse(access_token=create_access_token(user.id))


@router.get("/profile", response_model=UserResponse)
async def profile(user: CurrentUser) -> User:
    """Возвращает профиль пользователя, которому выдан Bearer-токен."""
    return user
