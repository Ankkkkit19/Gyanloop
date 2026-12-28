import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.academic import Semester


async def _login(client: AsyncClient, email: str, password: str) -> str:
    resp = await client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200
    return resp.json()["access_token"]


@pytest.mark.asyncio
async def test_exam_marks_publish_control_and_cgpa(
    client: AsyncClient, db_session: AsyncSession, seeded_users: dict
):
    admin_token = await _login(client, "admin@test.edu", "Admin@123")
    teacher_token = await _login(client, "teacher@test.edu", "Teacher@123")
    student_token = await _login(client, "student@test.edu", "Student@123")

    sem = (await db_session.execute(select(Semester))).scalar_one()

    # Admin creates unpublished exam
    exam_resp = await client.post(
        "/api/v1/exams",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "semester_id": str(sem.id),
            "name": "End Semester Exam",
            "exam_type": "external",
            "start_date": "2026-12-10",
            "end_date": "2026-12-20",
        },
    )
    assert exam_resp.status_code == 201
    exam_id = exam_resp.json()["id"]

    # Teacher enters marks (28 internal + 64 external = 92/100 -> O, 10.0)
    marks_resp = await client.post(
        f"/api/v1/exams/{exam_id}/marks/bulk",
        headers={"Authorization": f"Bearer {teacher_token}"},
        json={
            "subject_id": str(seeded_users["subject"].id),
            "section_id": str(seeded_users["section_a"].id),
            "entries": [
                {
                    "student_id": str(seeded_users["student"].id),
                    "internal_marks": 28,
                    "external_marks": 64,
                    "is_absent": False,
                }
            ],
        },
    )
    assert marks_resp.status_code == 200
    assert marks_resp.json()[0]["grade_letter"] == "O"

    # Student cannot see unpublished marksheet
    unpub_resp = await client.get(
        "/api/v1/exams/marksheet",
        headers={"Authorization": f"Bearer {student_token}"},
    )
    assert unpub_resp.status_code == 200
    assert len(unpub_resp.json()["records"]) == 0

    # Admin publishes exam -> student sees CGPA 10.0
    pub_resp = await client.post(
        f"/api/v1/exams/{exam_id}/publish?publish=true",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert pub_resp.status_code == 200

    final_resp = await client.get(
        "/api/v1/exams/marksheet",
        headers={"Authorization": f"Bearer {student_token}"},
    )
    assert final_resp.status_code == 200
    assert final_resp.json()["cgpa"] == 10.0
    assert len(final_resp.json()["records"]) == 1
