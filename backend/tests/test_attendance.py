import pytest
from httpx import AsyncClient


async def _login(client: AsyncClient, email: str, password: str) -> str:
    resp = await client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200
    return resp.json()["access_token"]


@pytest.mark.asyncio
async def test_attendance_session_edit_history_and_75_warning(client: AsyncClient, seeded_users: dict):
    teacher_token = await _login(client, "teacher@test.edu", "Teacher@123")
    student_token = await _login(client, "student@test.edu", "Student@123")

    subj_id = str(seeded_users["subject"].id)
    sec_a_id = str(seeded_users["section_a"].id)
    student_id = str(seeded_users["student"].id)

    # Create 2 sessions: 1 present, 1 absent -> 50% (< 75% warning)
    for idx, st in enumerate(["present", "absent"], start=1):
        resp = await client.post(
            "/api/v1/attendance/sessions",
            headers={"Authorization": f"Bearer {teacher_token}"},
            json={
                "subject_id": subj_id,
                "section_id": sec_a_id,
                "session_date": f"2026-12-0{idx}",
                "slot_label": f"Lecture {idx}",
                "records": [{"student_id": student_id, "status": st}],
            },
        )
        assert resp.status_code == 201

    # Student checks summary -> 50% and below_threshold=True
    sum_resp = await client.get(
        "/api/v1/attendance/summary",
        headers={"Authorization": f"Bearer {student_token}"},
    )
    assert sum_resp.status_code == 200
    items = sum_resp.json()
    assert len(items) == 1
    assert items[0]["percentage"] == 50.0
    assert items[0]["below_threshold"] is True

    # Teacher edits the absent record to present -> requires reason, creates history
    sess_resp = await client.get(
        "/api/v1/attendance/sessions",
        headers={"Authorization": f"Bearer {teacher_token}"},
    )
    absent_record_id = sess_resp.json()[0]["records"][0]["record_id"]

    edit_resp = await client.patch(
        f"/api/v1/attendance/records/{absent_record_id}",
        headers={"Authorization": f"Bearer {teacher_token}"},
        json={"status": "present", "reason": "Medical certificate verified"},
    )
    assert edit_resp.status_code == 200

    hist_resp = await client.get(
        f"/api/v1/attendance/records/{absent_record_id}/history",
        headers={"Authorization": f"Bearer {teacher_token}"},
    )
    assert hist_resp.status_code == 200
    assert len(hist_resp.json()) == 1
    assert hist_resp.json()[0]["reason"] == "Medical certificate verified"
