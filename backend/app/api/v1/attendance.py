import csv
import io
import uuid
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import ensure_teacher_assigned, get_current_user, get_linked_student_ids, require_roles
from app.core.database import get_db
from app.models.academic import Enrollment, Subject
from app.models.phase2 import AttendanceEditHistory, AttendanceRecord, AttendanceSession
from app.models.user import User
from app.schemas.phase2 import (
    AttendanceRecordEdit,
    AttendanceSessionCreate,
    AttendanceSummaryItem,
)
from app.services.audit import record_audit

router = APIRouter(prefix="/attendance", tags=["Attendance"])

ATTENDED_STATUSES = {"present", "late", "excused"}


@router.post("/sessions", status_code=status.HTTP_201_CREATED)
async def create_attendance_session(
    request: Request,
    payload: AttendanceSessionCreate,
    current_user: User = Depends(require_roles("admin", "teacher")),
    db: AsyncSession = Depends(get_db),
):
    if current_user.role == "teacher":
        await ensure_teacher_assigned(db, current_user.id, payload.subject_id, payload.section_id)

    session = AttendanceSession(
        subject_id=payload.subject_id,
        section_id=payload.section_id,
        teacher_id=current_user.id,
        session_date=payload.session_date,
        slot_label=payload.slot_label,
        topic_covered=payload.topic_covered,
    )
    db.add(session)
    await db.flush()

    for entry in payload.records:
        db.add(
            AttendanceRecord(
                session_id=session.id,
                student_id=entry.student_id,
                status=entry.status,
                remarks=entry.remarks,
            )
        )

    await record_audit(
        db,
        actor_id=current_user.id,
        action="attendance.session_create",
        entity_type="attendance_session",
        entity_id=str(session.id),
        after_data={"subject_id": str(payload.subject_id), "count": len(payload.records)},
        request=request,
    )
    await db.commit()
    return {"session_id": str(session.id), "recorded": len(payload.records)}


@router.get("/sessions")
async def list_attendance_sessions(
    subject_id: uuid.UUID | None = None,
    section_id: uuid.UUID | None = None,
    current_user: User = Depends(require_roles("admin", "teacher")),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(AttendanceSession).order_by(AttendanceSession.session_date.desc(), AttendanceSession.created_at.desc())
    if current_user.role == "teacher":
        stmt = stmt.where(AttendanceSession.teacher_id == current_user.id)
    if subject_id:
        stmt = stmt.where(AttendanceSession.subject_id == subject_id)
    if section_id:
        stmt = stmt.where(AttendanceSession.section_id == section_id)

    sessions = list((await db.execute(stmt.limit(50))).scalars().all())
    result = []
    for s in sessions:
        recs_res = await db.execute(
            select(AttendanceRecord, User)
            .join(User, User.id == AttendanceRecord.student_id)
            .where(AttendanceRecord.session_id == s.id)
            .order_by(User.full_name)
        )
        result.append(
            {
                "id": str(s.id),
                "subject_id": str(s.subject_id),
                "section_id": str(s.section_id),
                "session_date": s.session_date.isoformat(),
                "slot_label": s.slot_label,
                "topic_covered": s.topic_covered,
                "records": [
                    {
                        "record_id": str(r.id),
                        "student_id": str(u.id),
                        "student_name": u.full_name,
                        "status": r.status,
                        "remarks": r.remarks,
                    }
                    for r, u in recs_res.all()
                ],
            }
        )
    return result


@router.patch("/records/{record_id}")
async def edit_attendance_record(
    request: Request,
    record_id: uuid.UUID,
    payload: AttendanceRecordEdit,
    current_user: User = Depends(require_roles("admin", "teacher")),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(AttendanceRecord).where(AttendanceRecord.id == record_id))
    record = res.scalar_one_or_none()
    if not record:
        raise HTTPException(status_code=404, detail="Attendance record not found.")

    sess_res = await db.execute(select(AttendanceSession).where(AttendanceSession.id == record.session_id))
    session = sess_res.scalar_one()

    if current_user.role == "teacher":
        await ensure_teacher_assigned(db, current_user.id, session.subject_id, session.section_id)

    old_status = record.status
    record.status = payload.status
    if payload.remarks is not None:
        record.remarks = payload.remarks

    db.add(
        AttendanceEditHistory(
            record_id=record.id,
            edited_by=current_user.id,
            old_status=old_status,
            new_status=payload.status,
            reason=payload.reason,
        )
    )
    await record_audit(
        db,
        actor_id=current_user.id,
        action="attendance.record_edit",
        entity_type="attendance_record",
        entity_id=str(record.id),
        before_data={"status": old_status},
        after_data={"status": payload.status, "reason": payload.reason},
        request=request,
    )
    await db.commit()
    return {"record_id": str(record.id), "old_status": old_status, "new_status": payload.status}


@router.get("/records/{record_id}/history")
async def get_record_edit_history(
    record_id: uuid.UUID,
    current_user: User = Depends(require_roles("admin", "teacher")),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(AttendanceEditHistory, User)
        .join(User, User.id == AttendanceEditHistory.edited_by)
        .where(AttendanceEditHistory.record_id == record_id)
        .order_by(AttendanceEditHistory.edited_at.desc())
    )
    return [
        {
            "id": str(h.id),
            "old_status": h.old_status,
            "new_status": h.new_status,
            "reason": h.reason,
            "edited_by_name": u.full_name,
            "edited_at": h.edited_at.isoformat(),
        }
        for h, u in res.all()
    ]


@router.get("/summary", response_model=list[AttendanceSummaryItem])
async def get_attendance_summary(
    subject_id: uuid.UUID | None = None,
    student_id: uuid.UUID | None = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    target_student_ids: list[uuid.UUID] | None = None
    if current_user.role == "student":
        target_student_ids = [current_user.id]
    elif current_user.role == "parent":
        target_student_ids = await get_linked_student_ids(db, current_user.id)
        if not target_student_ids:
            return []
    elif student_id:
        target_student_ids = [student_id]

    stmt = (
        select(AttendanceRecord, AttendanceSession, Subject, User)
        .join(AttendanceSession, AttendanceSession.id == AttendanceRecord.session_id)
        .join(Subject, Subject.id == AttendanceSession.subject_id)
        .join(User, User.id == AttendanceRecord.student_id)
    )
    if target_student_ids is not None:
        stmt = stmt.where(AttendanceRecord.student_id.in_(target_student_ids))
    if subject_id:
        stmt = stmt.where(AttendanceSession.subject_id == subject_id)
    if current_user.role == "teacher":
        stmt = stmt.where(AttendanceSession.teacher_id == current_user.id)

    rows = (await db.execute(stmt)).all()
    grouped: dict[tuple[uuid.UUID, uuid.UUID], dict] = {}

    for rec, sess, subj, stu in rows:
        key = (stu.id, subj.id)
        if key not in grouped:
            grouped[key] = {
                "student_id": stu.id,
                "student_name": stu.full_name,
                "subject_id": subj.id,
                "subject_code": subj.code,
                "subject_name": subj.name,
                "total": 0,
                "attended": 0,
                "threshold": subj.attendance_threshold_pct,
            }
        grouped[key]["total"] += 1
        if rec.status in ATTENDED_STATUSES:
            grouped[key]["attended"] += 1

    output: list[AttendanceSummaryItem] = []
    for item in grouped.values():
        pct = round((item["attended"] / item["total"]) * 100.0, 2) if item["total"] > 0 else 100.0
        output.append(
            AttendanceSummaryItem(
                student_id=item["student_id"],
                student_name=item["student_name"],
                subject_id=item["subject_id"],
                subject_code=item["subject_code"],
                subject_name=item["subject_name"],
                total_sessions=item["total"],
                attended_sessions=item["attended"],
                percentage=pct,
                threshold_pct=item["threshold"],
                below_threshold=pct < item["threshold"],
            )
        )
    return output


@router.get("/export")
async def export_attendance_csv(
    subject_id: uuid.UUID | None = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    summary = await get_attendance_summary(
        subject_id=subject_id, student_id=None, current_user=current_user, db=db
    )
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Student", "Subject Code", "Subject Name", "Attended", "Total", "Percentage", "Threshold", "Status"])
    for row in summary:
        writer.writerow([
            row.student_name,
            row.subject_code,
            row.subject_name,
            row.attended_sessions,
            row.total_sessions,
            f"{row.percentage}%",
            f"{row.threshold_pct}%",
            "WARNING" if row.below_threshold else "OK",
        ])
    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="gyanloop_attendance.csv"'},
    )
