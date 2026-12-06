import logging
from datetime import UTC, datetime, timedelta
from unittest.mock import Mock

import pytest
from httpx import ASGITransport, AsyncClient, Response
from kombu.exceptions import OperationalError
from sqlalchemy import update

from src.core import notifications
from src.core.database import get_session_factory
from src.core.security import create_access_token
from src.main import app
from src.models.user import Role, User


@pytest.fixture(autouse=True)
def publish_notification(monkeypatch: pytest.MonkeyPatch) -> Mock:
    publisher = Mock()
    monkeypatch.setattr(notifications.send_task_created_email, "apply_async", publisher)
    return publisher


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


async def test_owner_crud(async_client: AsyncClient, auth_token: str) -> None:
    headers = _headers(auth_token)
    response = await async_client.post(
        "/tasks", headers=headers, json={"title": "Обновить зависимость", "description": "Устранить риск"}
    )
    assert response.status_code == 200
    task = response.json()
    profile = await async_client.get("/auth/profile", headers=headers)
    assert task["user_id"] == profile.json()["id"]
    assert task["status"] == "pending"
    assert task["priority"] == "medium"
    assert datetime.fromisoformat(task["deadline"]) == (
        datetime.fromisoformat(task["created_at"]) + timedelta(days=30)
    )

    url = f"/tasks/{task['id']}"
    assert (await async_client.get(url, headers=headers)).json() == task
    response = await async_client.get("/tasks", headers=headers)
    assert response.status_code == 200
    assert response.json() == {"items": [task], "total": 1, "limit": 20, "offset": 0}

    response = await async_client.put(url, headers=headers, json={"status": "in_progress"})
    assert response.status_code == 200
    updated = response.json()
    assert datetime.fromisoformat(updated["updated_at"]) > datetime.fromisoformat(task["updated_at"])
    assert updated == {**task, "status": "in_progress", "updated_at": updated["updated_at"]}
    assert (await async_client.get(url, headers=headers)).json() == updated

    deleted = await async_client.delete(url, headers=headers)
    assert deleted.status_code == 204
    assert deleted.content == b""
    assert (await async_client.get(url, headers=headers)).status_code == 404


async def test_task_access_by_role(async_client: AsyncClient, auth_token: str) -> None:
    owner_headers = _headers(auth_token)
    created = await async_client.post("/tasks", headers=owner_headers, json={"title": "Задача владельца"})
    assert created.status_code == 200
    task_id = created.json()["id"]
    url = f"/tasks/{task_id}"

    other_user = await async_client.post(
        "/auth/register",
        json={"email": "other@example.com", "password": "secure123", "name": "Другой пользователь"},
    )
    assert other_user.status_code == 201
    other_id = other_user.json()["id"]
    other_headers = _headers(create_access_token(other_id))
    own_task = await async_client.post("/tasks", headers=other_headers, json={"title": "Своя задача"})
    assert own_task.status_code == 200

    for method, kwargs in [("GET", {}), ("PUT", {"json": {"status": "done"}}), ("DELETE", {})]:
        foreign = await async_client.request(method, url, headers=other_headers, **kwargs)
        missing = await async_client.request(method, "/tasks/999", headers=other_headers, **kwargs)
        assert foreign.status_code == missing.status_code == 404
        assert foreign.json() == missing.json()
    response = await async_client.get("/tasks", headers=other_headers)
    assert response.status_code == 200
    assert response.json() == {"items": [own_task.json()], "total": 1, "limit": 20, "offset": 0}

    async with get_session_factory().begin() as session:
        await session.execute(update(User).where(User.id == other_id).values(role=Role.ADMIN))
    response = await async_client.get("/tasks", headers=other_headers)
    assert response.status_code == 200
    page = response.json()
    assert page["total"] == 2
    assert {item["id"] for item in page["items"]} == {task_id, own_task.json()["id"]}
    assert (await async_client.get(url, headers=other_headers)).status_code == 200
    response = await async_client.put(url, headers=other_headers, json={"status": "done"})
    assert response.status_code == 200
    assert response.json()["status"] == "done"
    assert (await async_client.delete(url, headers=other_headers)).status_code == 204


async def test_create_task_with_explicit_owner(
    async_client: AsyncClient, auth_token: str, publish_notification: Mock
) -> None:
    headers = _headers(auth_token)
    profile = await async_client.get("/auth/profile", headers=headers)
    assert profile.status_code == 200
    actor_id = profile.json()["id"]
    registered = await async_client.post(
        "/auth/register",
        json={"email": "owner@example.com", "password": "secure123", "name": "Владелец задачи"},
    )
    assert registered.status_code == 201
    owner_id = registered.json()["id"]

    async def create(user_id: int) -> Response:
        return await async_client.post(
            "/tasks",
            headers=headers,
            json={"title": "Исправить риск", "description": "Служебное описание", "user_id": user_id},
        )

    own_task = await create(actor_id)
    assert own_task.status_code == 200
    assert own_task.json()["user_id"] == actor_id
    for user_id in (owner_id, 999):
        assert (await create(user_id)).status_code == 403

    async with get_session_factory().begin() as session:
        await session.execute(update(User).where(User.id == actor_id).values(role=Role.ADMIN))
    for user_id in (999, 2**31):
        assert (await create(user_id)).status_code == 404

    assigned = await create(owner_id)
    assert assigned.status_code == 200
    task = assigned.json()
    assert task["user_id"] == owner_id
    assert publish_notification.call_count == 2
    publish_notification.assert_called_with(
        args=("owner@example.com", task["title"], task["priority"], task["deadline"])
    )
    owner_headers = _headers(create_access_token(owner_id))
    response = await async_client.get(f"/tasks/{task['id']}", headers=owner_headers)
    assert response.status_code == 200
    assert response.json() == task
    response = await async_client.get("/tasks", headers=owner_headers)
    assert response.status_code == 200
    assert response.json()["items"] == [task]


async def test_task_saved_when_notification_broker_unavailable(
    async_client: AsyncClient,
    auth_token: str,
    publish_notification: Mock,
    caplog: pytest.LogCaptureFixture,
) -> None:
    publish_notification.side_effect = OperationalError("Брокер недоступен")
    headers = _headers(auth_token)

    with caplog.at_level(logging.ERROR, logger=notifications.__name__):
        created = await async_client.post("/tasks", headers=headers, json={"title": "Сохранённая задача"})

    assert created.status_code == 200
    task = created.json()
    assert (await async_client.get(f"/tasks/{task['id']}", headers=headers)).json() == task
    assert "Не удалось поставить уведомление" in caplog.text


@pytest.mark.parametrize(("priority", "days"), [("low", 90), ("medium", 30), ("high", 7)])
async def test_create_task_sets_deadline_by_priority(
    async_client: AsyncClient, auth_token: str, priority: str, days: int
) -> None:
    response = await async_client.post(
        "/tasks",
        headers=_headers(auth_token),
        json={"title": "Исправить риск", "priority": priority},
    )
    assert response.status_code == 200
    task = response.json()
    created_at = datetime.fromisoformat(task["created_at"])
    deadline = datetime.fromisoformat(task["deadline"])
    assert deadline - created_at == timedelta(days=days)


async def test_list_tasks_pagination(async_client: AsyncClient, auth_token: str) -> None:
    headers = _headers(auth_token)
    created_ids = []
    for index in range(3):
        response = await async_client.post(
            "/tasks", headers=headers, json={"title": f"Задача {index}"}
        )
        assert response.status_code == 200
        created_ids.append(response.json()["id"])
    ordered_ids = created_ids[::-1]

    for offset, expected_ids in ((0, ordered_ids[:2]), (2, ordered_ids[2:]), (3, [])):
        response = await async_client.get("/tasks", headers=headers, params={"limit": 2, "offset": offset})
        assert response.status_code == 200
        page = response.json()
        assert page["total"] == 3
        assert page["limit"] == 2
        assert page["offset"] == offset
        assert [item["id"] for item in page["items"]] == expected_ids

    for query in ("limit=0", "limit=101", "offset=-1"):
        response = await async_client.get(f"/tasks?{query}", headers=headers)
        assert response.status_code == 422


async def test_list_tasks_filters(async_client: AsyncClient, auth_token: str) -> None:
    headers = _headers(auth_token)
    now = datetime.now(UTC)
    past = (now - timedelta(days=1)).isoformat()
    future = (now + timedelta(days=1)).isoformat()
    ids = []
    for task_status, priority, deadline in (
        ("pending", "high", past),
        ("pending", "high", future),
        ("pending", "low", future),
        ("done", "high", past),
    ):
        response = await async_client.post(
            "/tasks",
            headers=headers,
            json={"title": "Задача", "status": task_status, "priority": priority, "deadline": deadline},
        )
        assert response.status_code == 200
        ids.append(response.json()["id"])

    overdue_id, future_high_id, future_low_id, done_id = ids
    for params, total, expected_ids in (
        ({"status": "pending", "priority": "high", "limit": 1, "offset": 1}, 2, [overdue_id]),
        ({"overdue": "true"}, 1, [overdue_id]),
        ({"overdue": "false"}, 3, [done_id, future_low_id, future_high_id]),
        ({"status": "done", "overdue": "true"}, 0, []),
    ):
        response = await async_client.get("/tasks", headers=headers, params=params)
        assert response.status_code == 200
        page = response.json()
        assert page["total"] == total
        assert [item["id"] for item in page["items"]] == expected_ids

    for query in ("status=unknown", "priority=unknown", "overdue=unknown"):
        response = await async_client.get(f"/tasks?{query}", headers=headers)
        assert response.status_code == 422


@pytest.mark.parametrize(
    "fields",
    [
        {"title": " "},
        {"status": "unknown"},
        {"priority": "unknown"},
        {"description": "\x00"},
        {"deadline": "0001-01-01T00:00:00+01:00"},
    ],
)
async def test_reject_invalid_task(
    async_client: AsyncClient, auth_token: str, fields: dict[str, str]
) -> None:
    response = await async_client.post(
        "/tasks", headers=_headers(auth_token), json={"title": "Исправить риск", **fields}
    )
    assert response.status_code == 422


async def test_reject_invalid_update(async_client: AsyncClient, auth_token: str) -> None:
    headers = _headers(auth_token)
    created = await async_client.post(
        "/tasks", headers=headers, json={"title": "Задача", "deadline": "2026-12-10T18:00:00+03:00"}
    )
    assert created.status_code == 200
    task = created.json()
    assert task["deadline"] == "2026-12-10T15:00:00"
    url = f"/tasks/{task['id']}"
    for data in ({"deadline": None}, {"deadline": "9999-12-31T23:59:59-01:00"}, {"user_id": 2}):
        assert (await async_client.put(url, headers=headers, json=data)).status_code == 422
    assert (await async_client.get(url, headers=headers)).json() == task


@pytest.mark.parametrize(
    "method,path,payload",
    [
        ("POST", "/tasks", {"title": "Задача"}),
        ("GET", "/tasks", None),
        ("GET", "/tasks/1", None),
        ("PUT", "/tasks/1", {"status": "done"}),
        ("DELETE", "/tasks/1", None),
    ],
)
async def test_tasks_require_auth(method: str, path: str, payload: dict[str, str] | None) -> None:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.request(method, path, json=payload)
        assert response.status_code == 401
