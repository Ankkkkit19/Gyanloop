import pytest
from httpx import AsyncClient


async def _login(client: AsyncClient, email: str, password: str) -> str:
    resp = await client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200
    return resp.json()["access_token"]


@pytest.mark.asyncio
async def test_student_cannot_access_admin_endpoints(client: AsyncClient, seeded_users: dict):
    token = await _login(client, "student@test.edu", "Student@123")
    resp = await client.get("/api/v1/admin/users", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_teacher_roster_scoped_to_assigned_section(client: AsyncClient, seeded_users: dict):
    token = await _login(client, "teacher@test.edu", "Teacher@123")
    subj_id = str(seeded_users["subject"].id)
    sec_a_id = str(seeded_users["section_a"].id)
    sec_b_id = str(seeded_users["section_b"].id)

    # Assigned section A succeeds
    ok_resp = await client.get(
        f"/api/v1/academics/roster?subject_id={subj_id}&section_id={sec_a_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert ok_resp.status_code == 200
    assert len(ok_resp.json()) == 1

    # Unassigned section B is forbidden
    forbidden_resp = await client.get(
        f"/api/v1/academics/roster?subject_id={subj_id}&section_id={sec_b_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert forbidden_resp.status_code == 403


@pytest.mark.asyncio
async def test_public_search_excludes_personal_records(client: AsyncClient, seeded_users: dict):
    resp = await client.get("/api/v1/public/search?q=Algorithms")
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["subjects"]) == 1
    assert "users" not in body
