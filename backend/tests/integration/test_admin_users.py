import pytest
from httpx import AsyncClient
from sqlalchemy import update

from src.core.database import get_session_factory
from src.models import Role, User


@pytest.fixture
async def admin_headers(async_client: AsyncClient, auth_token: str) -> dict[str, str]:
    headers = {"Authorization": f"Bearer {auth_token}"}
    profile = await async_client.get("/auth/profile", headers=headers)
    assert profile.status_code == 200
    user_id = profile.json()["id"]
    async with get_session_factory().begin() as session:
        await session.execute(update(User).where(User.id == user_id).values(role=Role.ADMIN))
    return headers


async def test_list_users_requires_admin_and_returns_public_fields(
    async_client: AsyncClient, auth_token: str
) -> None:
    headers = {"Authorization": f"Bearer {auth_token}"}
    assert (await async_client.get("/admin/users")).status_code == 401
    assert (await async_client.get("/admin/users", headers=headers)).status_code == 403

    profile = await async_client.get("/auth/profile", headers=headers)
    assert profile.status_code == 200
    caller = profile.json()
    registered = await async_client.post(
        "/auth/register",
        json={"email": "other@example.com", "password": "secure123", "name": "Другой пользователь"},
    )
    assert registered.status_code == 201
    async with get_session_factory().begin() as session:
        await session.execute(update(User).where(User.id == caller["id"]).values(role=Role.ADMIN))

    response = await async_client.get("/admin/users", headers=headers)
    assert response.status_code == 200
    users = response.json()
    assert users == [{**caller, "role": "ADMIN"}, registered.json()]
    assert all(set(user) == {"id", "email", "name", "role", "created_at"} for user in users)


async def test_update_role_updates_access_for_existing_token(
    async_client: AsyncClient, admin_headers: dict[str, str]
) -> None:
    credentials = {"email": "other@example.com", "password": "secure123"}
    registered = await async_client.post(
        "/auth/register", json={**credentials, "name": "Другой пользователь"}
    )
    assert registered.status_code == 201
    user = registered.json()
    login = await async_client.post("/auth/login", json=credentials)
    assert login.status_code == 200
    user_headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    path = f"/admin/users/{user['id']}/role"
    assert (await async_client.get("/admin/users", headers=user_headers)).status_code == 403

    promoted = await async_client.put(path, headers=admin_headers, json={"role": "ADMIN"})
    assert promoted.status_code == 200
    assert promoted.json() == {**user, "role": "ADMIN"}
    assert (await async_client.get("/admin/users", headers=user_headers)).status_code == 200

    demoted = await async_client.put(path, headers=admin_headers, json={"role": "USER"})
    assert demoted.status_code == 200
    assert demoted.json() == user
    assert (await async_client.get("/admin/users", headers=user_headers)).status_code == 403


async def test_update_role_rejects_unauthorized_requests(
    async_client: AsyncClient, auth_token: str
) -> None:
    path = "/admin/users/1/role"
    body = {"role": "ADMIN"}
    assert (await async_client.put(path, json=body)).status_code == 401
    response = await async_client.put(
        path, headers={"Authorization": f"Bearer {auth_token}"}, json=body
    )
    assert response.status_code == 403


async def test_update_role_rejects_invalid_targets_and_roles(
    async_client: AsyncClient, admin_headers: dict[str, str]
) -> None:
    profile = await async_client.get("/auth/profile", headers=admin_headers)
    assert profile.status_code == 200
    admin_id = profile.json()["id"]
    own_role = await async_client.put(
        f"/admin/users/{admin_id}/role", headers=admin_headers, json={"role": "USER"}
    )
    assert own_role.status_code == 409
    assert (await async_client.get("/admin/users", headers=admin_headers)).status_code == 200

    missing_user = await async_client.put(
        "/admin/users/9999/role", headers=admin_headers, json={"role": "ADMIN"}
    )
    assert missing_user.status_code == 404
    invalid_role = await async_client.put(
        "/admin/users/9999/role", headers=admin_headers, json={"role": "UNKNOWN"}
    )
    assert invalid_role.status_code == 422
