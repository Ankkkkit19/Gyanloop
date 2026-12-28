from datetime import date
import uuid
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_current_user, get_linked_student_ids, require_roles
from app.core.database import get_db
from app.models.phase2 import AttendanceEditHistory, AttendanceRecord, AttendanceSession
from app.models.phase4 import AcademicEvent, LeaveApplication
from app.models.user import User
from app.services.audit import record_audit

router = APIRouter(tags=["Leaves & Academic Calendar"])


class LeaveCreate(BaseModel):
    from_date: date
    to_date: date
    reason: str = Field(min_length=5)


class LeaveReview(BaseModel):
    status: str  # approved | rejected
    review_note: str | None = None


class EventCreate(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    event_type: str = "event"
    start_date: date
    end_date: date
    description: str | None = None


# --- Module 14: Leave Applications Linked to Attendance ---
@router.get("/leaves")
async def list_leaves(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = (
        select(LeaveApplication, User)
        .join(User, User.id == LeaveApplication.student_id)
        .order_by(LeaveApplication.created_at.desc())
    )
    if current_user.role == "student":
        stmt = stmt.where(LeaveApplication.student_id == current_user.id)
    elif current_user.role == "parent":
        ward_ids = await get_linked_student_ids(db, current_user.id)
        if not ward_ids:
            return []
        stmt = stmt.where(LeaveApplication.student_id.in_(ward_ids))

    rows = (await db.execute(stmt)).all()
    return [
        {
            "id": str(lv.id),
            "student_name": stu.full_name,
            "from_date": lv.from_date.isoformat(),
            "to_date": lv.to_date.isoformat(),
            "reason": lv.reason,
            "status": lv.status,
            "review_note": lv.review_note,
        }
        for lv, stu in rows
    ]


@router.post("/leaves", status_code=status.HTTP_201_CREATED)
async def apply_leave(
    payload: LeaveCreate,
    current_user: User = Depends(require_roles("student")),
    db: AsyncSession = Depends(get_db),
):
    if payload.to_date < payload.from_date:
        raise HTTPException(status_code=400, detail="to_date must be >= from_date.")
    lv = LeaveApplication(student_id=current_user.id, **payload.model_dump())
    db.add(lv)
    await db.commit()
    await db.refresh(lv)
    return {"id": str(lv.id), "status": lv.status}


@router.post("/leaves/{leave_id}/review")
async def review_leave(
    request: Request,
    leave_id: uuid.UUID,
    payload: LeaveReview,
    current_user: User = Depends(require_roles("admin", "teacher")),
    db: AsyncSession = Depends(get_db),
):
    if payload.status not in {"approved", "rejected"}:
        raise HTTPException(status_code=400, detail="Status must be approved or rejected.")
    lv = (await db.execute(select(LeaveApplication).where(LeaveApplication.id == leave_id))).scalar_one_or_none()
    if not lv:
        raise HTTPException(status_code=404, detail="Leave application not found.")

    lv.status = payload.status
    lv.reviewed_by = current_user.id
    lv.review_note = payload.review_note

    excused_count = 0
    if payload.status == "approved":
        recs = (
            await db.execute(
                select(AttendanceRecord)
                .join(AttendanceSession, AttendanceSession.id == AttendanceRecord.session_id)
                .where(
                    AttendanceRecord.student_id == lv.student_id,
                    AttendanceSession.session_date >= lv.from_date,
                    AttendanceSession.session_date <= lv.to_date,
                    AttendanceRecord.status == "absent",
                )
            )
        ).scalars().all()
        for rec in recs:
            old = rec.status
            rec.status = "excused"
            db.add(
                AttendanceEditHistory(
                    record_id=rec.id,
                    edited_by=current_user.id,
                    old_status=old,
                    new_status="excused",
                    reason=f"Approved leave ({lv.from_date} to {lv.to_date})",
                )
            )
            excused_count += 1

    await record_audit(
        db,
        actor_id=current_user.id,
        action=f"leave.{payload.status}",
        entity_type="leave_application",
        entity_id=str(lv.id),
        after_data={"excused_records": excused_count},
        request=request,
    )
    await db.commit()
    return {"status": lv.status, "excused_records": excused_count}


# --- Module 15: Academic Calendar ---
@router.get("/calendar/events")
async def list_calendar_events(db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(AcademicEvent).order_by(AcademicEvent.start_date))
    return [
        {
            "id": str(ev.id),
            "title": ev.title,
            "event_type": ev.event_type,
            "start_date": ev.start_date.isoformat(),
            "end_date": ev.end_date.isoformat(),
            "description": ev.description,
        }
        for ev in res.scalars().all()
    ]


@router.post("/calendar/events", status_code=status.HTTP_201_CREATED)
async def create_calendar_event(
    payload: EventCreate,
    current_user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
):
    ev = AcademicEvent(**payload.model_dump())
    db.add(ev)
    await db.commit()
    await db.refresh(ev)
    return {"id": str(ev.id)}
