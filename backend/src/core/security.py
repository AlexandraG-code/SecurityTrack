from datetime import UTC, datetime, timedelta

import bcrypt
from jose import JWTError, jwt

from src.core.config import get_settings

ALGORITHM = "HS256"
MAX_PASSWORD_BYTES = 72  # ограничение алгоритма bcrypt


def hash_password(password: str) -> str:
    """Возвращает строку bcrypt с новой солью для пароля в UTF-8."""
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, hashed_password: str) -> bool:
    """Сверяет пароль с хешем, предварительно проверяя ограничение bcrypt в байтах."""
    encoded = password.encode()
    if len(encoded) > MAX_PASSWORD_BYTES:
        return False
    return bcrypt.checkpw(encoded, hashed_password.encode())


def create_access_token(user_id: int) -> str:
    """Подписывает JWT с ID пользователя и сроком действия из настроек."""
    settings = get_settings()
    expires_at = datetime.now(UTC) + timedelta(minutes=settings.jwt_expire_minutes)
    return jwt.encode(
        {"sub": str(user_id), "exp": expires_at},
        settings.jwt_secret.get_secret_value(),
        algorithm=ALGORITHM,
    )


def decode_access_token(token: str) -> int | None:
    """Возвращает id пользователя или None, если токен недействителен."""
    try:
        payload = jwt.decode(
            token,
            get_settings().jwt_secret.get_secret_value(),
            algorithms=[ALGORITHM],
            options={"require_exp": True, "require_sub": True},
        )
        return int(payload["sub"])
    except (JWTError, ValueError):
        return None
