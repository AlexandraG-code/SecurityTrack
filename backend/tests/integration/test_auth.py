import pytest
from httpx import AsyncClient


async def test_register_returns_user_without_password(async_client: AsyncClient, user_data):
    response = await async_client.post("/auth/register", json=user_data)

    assert response.status_code == 201
    body = response.json()
    assert body["email"] == user_data["email"]
    assert body["role"] == "USER"
    assert set(body) == {"id", "email", "name", "role", "created_at"}


async def test_register_ignores_requested_role(async_client: AsyncClient, user_data):
    response = await async_client.post("/auth/register", json={**user_data, "role": "ADMIN"})

    assert response.json()["role"] == "USER"


async def test_register_duplicate_email_in_other_case(async_client: AsyncClient, user_data):
    await async_client.post("/auth/register", json=user_data)

    response = await async_client.post(
        "/auth/register", json={**user_data, "email": user_data["email"].upper()}
    )

    assert response.status_code == 409


@pytest.mark.parametrize("password", ["qz1!xv7", "я" * 37])
async def test_register_rejects_bad_password_without_echo(
    async_client: AsyncClient, user_data, password
):
    response = await async_client.post("/auth/register", json={**user_data, "password": password})

    assert response.status_code == 422
    assert password not in response.text


async def test_validation_error_does_not_echo_password(async_client: AsyncClient):
    response = await async_client.post(
        "/auth/register", json={"email": "user@example.com", "password": "secret-value-1"}
    )

    assert response.status_code == 422
    assert "secret-value-1" not in response.text


async def test_login_and_profile(async_client: AsyncClient, auth_token, user_data):
    response = await async_client.get(
        "/auth/profile", headers={"Authorization": f"Bearer {auth_token}"}
    )

    assert response.status_code == 200
    assert response.json()["email"] == user_data["email"]


async def test_login_errors_are_indistinguishable(async_client: AsyncClient, user_data):
    await async_client.post("/auth/register", json=user_data)

    wrong_password = await async_client.post(
        "/auth/login", json={"email": user_data["email"], "password": "wrong-password"}
    )
    unknown_email = await async_client.post(
        "/auth/login", json={"email": "nobody@example.com", "password": "wrong-password"}
    )

    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json()


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer forged"}])
async def test_profile_requires_valid_token(async_client: AsyncClient, headers):
    response = await async_client.get("/auth/profile", headers=headers)

    assert response.status_code == 401
