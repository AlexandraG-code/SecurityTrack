import logging
from unittest.mock import MagicMock

import pytest

from src.core import notifications
from src.core.config import NotificationSettings


def test_worker_logs_recipient_and_subject_without_smtp(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    smtp = MagicMock()
    monkeypatch.setattr(notifications.smtplib, "SMTP", smtp)
    monkeypatch.setattr(notifications, "get_notification_settings", lambda: NotificationSettings(smtp_host=""))

    with caplog.at_level(logging.INFO, logger=notifications.__name__):
        notifications.send_task_created_email.run(
            "owner@example.com", "Исправить риск", "high", "2026-12-10T12:00:00"
        )

    smtp.assert_not_called()
    assert "owner@example.com" in caplog.text
    assert notifications.TASK_CREATED_SUBJECT in caplog.text


def test_worker_sends_task_fields_to_owner(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = NotificationSettings(
        smtp_host="smtp.example.com",
        smtp_port=587,
        smtp_from="sender@example.com",
        smtp_username="sender",
        smtp_password="test-password",
        smtp_starttls=True,
    )
    smtp = MagicMock()
    monkeypatch.setattr(notifications, "get_notification_settings", lambda: settings)
    monkeypatch.setattr(notifications.smtplib, "SMTP", smtp)

    notifications.send_task_created_email.run(
        "owner@example.com", "Исправить риск", "high", "2026-12-10T12:00:00"
    )

    smtp.assert_called_once_with("smtp.example.com", 587, timeout=5)
    connection = smtp.return_value.__enter__.return_value
    connection.starttls.assert_called_once()
    connection.login.assert_called_once_with("sender", "test-password")
    connection.send_message.assert_called_once()
    message = connection.send_message.call_args.args[0]
    assert message["To"] == "owner@example.com"
    assert message["From"] == "sender@example.com"
    assert message["Subject"] == notifications.TASK_CREATED_SUBJECT
    assert message.get_content() == (
        "Название: Исправить риск\nПриоритет: high\nСрок исправления (UTC): 2026-12-10T12:00:00\n"
    )
