from datetime import date, time
import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_current_user, get_linked_student_ids, require_roles
from app.core.database import get_db
from app.models.academic import Enrollment, Section, Subject
from app.models.phase3 import TimetableSlot, TimetableSubstitution
from app.models.user import User

router = APIRouter(prefix="/timetable", tags=["Timetable & Substitutions"])

DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


class SlotCreate(BaseModel):
    section_id: uuid.UUID
    subject_id: uuid.UUID
    teacher_id: uuid.UUID
    day_of_week: int = Field(ge=0, le=6)
    start_time: time
    end_time: time
    room: str = Field(min_length=1, max_length=40)


class SubstitutionCreate(BaseModel):
    slot_id: uuid.UUID
    sub_date: date
    substitute_teacher_id: uuid.UUID | None = None
    reason: str = Field(min_length=2, max_length=255)
    status: str = "scheduled"


@router.post("/slots", status_code=status.HTTP_201_CREATED)
async def create_slot(
    payload: SlotCreate,
    current_user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
):
    slot = TimetableSlot(**payload.model_dump())
    db.add(slot)
    await db.commit()
    await db.refresh(slot)
    return {"id": str(slot.id)}


@router.post("/substitutions", status_code=status.HTTP_201_CREATED)
async def create_substitution(
    payload: SubstitutionCreate,
    current_user: User = Depends(require_roles("admin", "teacher")),
    db: AsyncSession = Depends(get_db),
):
    sub = TimetableSubstitution(**payload.model_dump())
    db.add(sub)
    await db.commit()
    await db.refresh(sub)
    return {"id": str(sub.id)}


@router.get("/my-schedule")
async def get_my_schedule(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = (
        select(TimetableSlot, Subject, Section, User)
        .join(Subject, Subject.id == TimetableSlot.subject_id)
        .join(Section, Section.id == TimetableSlot.section_id)
        .join(User, User.id == TimetableSlot.teacher_id)
        .order_by(TimetableSlot.day_of_week, TimetableSlot.start_time)
    )

    if current_user.role == "teacher":
        stmt = stmt.where(TimetableSlot.teacher_id == current_user.id)
    elif current_user.role == "student":
        sec_ids = select(Enrollment.section_id).where(
            Enrollment.student_id == current_user.id, Enrollment.status == "active"
        )
        stmt = stmt.where(TimetableSlot.section_id.in_(sec_ids))
    elif current_user.role == "parent":
        ward_ids = await get_linked_student_ids(db, current_user.id)
        if not ward_ids:
            return []
        sec_ids = select(Enrollment.section_id).where(
            Enrollment.student_id.in_(ward_ids), Enrollment.status == "active"
        )
        stmt = stmt.where(TimetableSlot.section_id.in_(sec_ids))

    rows = (await db.execute(stmt)).all()
    items = []
    for slot, subj, sec, teacher in rows:
        sub_res = await db.execute(
            select(TimetableSubstitution)
            .where(TimetableSubstitution.slot_id == slot.id, TimetableSubstitution.sub_date >= date.today())
            .order_by(TimetableSubstitution.sub_date)
            .limit(1)
        )
        sub = sub_res.scalar_one_or_none()
        items.append(
            {
                "id": str(slot.id),
                "day_of_week": slot.day_of_week,
                "day_name": DAY_NAMES[slot.day_of_week],
                "start_time": slot.start_time.strftime("%H:%M"),
                "end_time": slot.end_time.strftime("%H:%M"),
                "room": slot.room,
                "subject_code": subj.code,
                "subject_name": subj.name,
                "section_name": sec.name,
                "teacher_name": teacher.full_name,
                "upcoming_substitution": (
                    {
                        "sub_date": sub.sub_date.isoformat(),
                        "status": sub.status,
                        "reason": sub.reason,
                    }
                    if sub
                    else None
                ),
            }
        )
    return items
