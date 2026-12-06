from functools import lru_cache
from pathlib import Path

from pydantic import EmailStr, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class RedisSettings(BaseSettings):
    """Общие настройки окружения и адрес брокера Redis."""

    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    redis_url: str = "redis://localhost:6379/0"


class Settings(RedisSettings):
    """Читает конфигурацию API из окружения и .env в каталоге бэкенда."""

    database_url: str
    jwt_secret: SecretStr = Field(min_length=32)
    jwt_expire_minutes: int = Field(default=30, gt=0)


class NotificationSettings(RedisSettings):
    """Настройки очереди и SMTP для воркера уведомлений."""

    smtp_host: str = ""
    smtp_port: int = Field(default=587, ge=1, le=65535)
    smtp_from: EmailStr = "securitytrack@example.com"
    smtp_username: str = ""
    smtp_password: SecretStr = SecretStr("")
    smtp_starttls: bool = True


@lru_cache
def get_settings() -> Settings:
    """Валидирует настройки при первом обращении и кеширует экземпляр."""
    return Settings()


@lru_cache
def get_notification_settings() -> NotificationSettings:
    """Загружает параметры уведомлений при первом обращении."""
    return NotificationSettings()
