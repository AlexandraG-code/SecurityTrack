import logging
import smtplib
import ssl
from datetime import datetime
from email.message import EmailMessage

from celery import Celery
from kombu.exceptions import OperationalError
from redis.exceptions import RedisError

from src.core.config import RedisSettings, get_notification_settings
from src.models.task import TaskPriority


logger = logging.getLogger(__name__)
TASK_CREATED_SUBJECT = "Новая задача SecurityTrack"


def _celery_settings() -> dict[str, object]:
    return {
        "broker_url": RedisSettings().redis_url,
        "broker_connection_retry_on_startup": True,
        "broker_transport_options": {
            "socket_connect_timeout": 2,
            "socket_timeout": 2,
            "max_retries": 0,
        },
        "task_publish_retry": False,
        "task_ignore_result": True,
    }


celery_app = Celery("securitytrack")
celery_app.add_defaults(_celery_settings)


@celery_app.task(name="securitytrack.send_task_created_email")
def send_task_created_email(recipient: str, title: str, priority: str, deadline: str) -> None:
    """Отправляет владельцу письмо с названием, приоритетом и сроком задачи."""
    settings = get_notification_settings()
    if not settings.smtp_host:
        logger.info("SMTP не настроен. Получатель: %s. Тема: %s.", recipient, TASK_CREATED_SUBJECT)
        return

    message = EmailMessage()
    message["From"] = settings.smtp_from
    message["To"] = recipient
    message["Subject"] = TASK_CREATED_SUBJECT
    message.set_content(
        f"Название: {title}\nПриоритет: {priority}\nСрок исправления (UTC): {deadline}\n"
    )

    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=5) as smtp:
        if settings.smtp_starttls:
            smtp.starttls(context=ssl.create_default_context())
        if settings.smtp_username:
            smtp.login(settings.smtp_username, settings.smtp_password.get_secret_value())
        smtp.send_message(message)


def enqueue_task_created_email(
    recipient: str, title: str, priority: TaskPriority, deadline: datetime
) -> None:
    """Публикует уведомление и журналирует сбой брокера после сохранения задачи."""
    try:
        send_task_created_email.apply_async(args=(recipient, title, priority.value, deadline.isoformat()))
    except (OperationalError, RedisError, OSError):
        logger.exception("Не удалось поставить уведомление о новой задаче в очередь.")
