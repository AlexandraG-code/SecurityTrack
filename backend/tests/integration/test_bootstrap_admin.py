import pytest
from httpx import AsyncClient

from src.core.config import get_settings
from src.main import app


async def test_bootstrap_admin_survives_restart_without_overwriting_password(
    async_client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    email = "bootstrap@example.com"
    password = "first-admin-password"
    monkeypatch.setenv("BOOTSTRAP_ADMIN_EMAIL", email.upper())
    monkeypatch.setenv("BOOTSTRAP_ADMIN_PASSWORD", password)
    get_settings.cache_clear()

    async with app.router.lifespan_context(app):
        response = await async_client.post("/auth/login", json={"email": email, "password": password})
        assert response.status_code == 200
        token = response.json()["access_token"]

    monkeypatch.setenv("BOOTSTRAP_ADMIN_PASSWORD", "different-admin-password")
    get_settings.cache_clear()
    async with app.router.lifespan_context(app):
        wrong_password = await async_client.post(
            "/auth/login", json={"email": email, "password": "different-admin-password"}
        )
        assert wrong_password.status_code == 401
        response = await async_client.get(
            "/admin/users", headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        assert [(user["email"], user["role"]) for user in response.json()] == [(email, "ADMIN")]

    monkeypatch.delenv("BOOTSTRAP_ADMIN_EMAIL")
    monkeypatch.delenv("BOOTSTRAP_ADMIN_PASSWORD")
    get_settings.cache_clear()
    async with app.router.lifespan_context(app):
        response = await async_client.post("/auth/login", json={"email": email, "password": password})
        assert response.status_code == 200


async def test_bootstrap_admin_does_not_promote_existing_user(
    async_client: AsyncClient, user_data: dict[str, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    response = await async_client.post("/auth/register", json=user_data)
    assert response.status_code == 201
    monkeypatch.setenv("BOOTSTRAP_ADMIN_EMAIL", user_data["email"])
    monkeypatch.setenv("BOOTSTRAP_ADMIN_PASSWORD", user_data["password"])
    get_settings.cache_clear()

    with pytest.raises(RuntimeError, match="Email первого администратора занят"):
        async with app.router.lifespan_context(app):
            pytest.fail("Запуск должен завершиться ошибкой")

    response = await async_client.post(
        "/auth/login", json={"email": user_data["email"], "password": user_data["password"]}
    )
    token = response.json()["access_token"]
    response = await async_client.get("/admin/users", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 403
