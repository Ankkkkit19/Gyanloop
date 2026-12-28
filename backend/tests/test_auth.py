import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_login_refresh_and_logout(client: AsyncClient, seeded_users: dict):
    resp = await client.post(
        "/api/v1/auth/login",
        json={"email": "student@test.edu", "password": "Student@123"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["user"]["role"] == "student"
    assert "access_token" in data
    assert "gyanloop_refresh_token" in resp.cookies

    # Profile with access token
    me_resp = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {data['access_token']}"},
    )
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == "student@test.edu"

    # Refresh token rotation
    refresh_resp = await client.post("/api/v1/auth/refresh")
    assert refresh_resp.status_code == 200
    assert refresh_resp.json()["access_token"]

    # Logout revokes refresh token
    logout_resp = await client.post("/api/v1/auth/logout")
    assert logout_resp.status_code == 200
    after_logout = await client.post("/api/v1/auth/refresh")
    assert after_logout.status_code == 401


@pytest.mark.asyncio
async def test_invalid_login_rejected(client: AsyncClient, seeded_users: dict):
    resp = await client.post(
        "/api/v1/auth/login",
        json={"email": "student@test.edu", "password": "WrongPassword"},
    )
    assert resp.status_code == 401
