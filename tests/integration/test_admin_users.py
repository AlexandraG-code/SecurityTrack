from httpx import AsyncClient
from sqlalchemy import update

from src.core.database import get_session_factory
from src.models import Role, User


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
