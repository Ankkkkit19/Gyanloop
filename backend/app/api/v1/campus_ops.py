from datetime import date, datetime, timezone
import hashlib
import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_current_user, get_linked_student_ids, require_roles
from app.core.database import get_db
from app.models.academic import Subject
from app.models.phase2 import AttendanceRecord, AttendanceSession, ExamMark
from app.models.phase4 import FeeRecord, FeedbackForm, FeedbackResponse, ProjectInternship, SyllabusUnit
from app.models.user import User

router = APIRouter(tags=["Fees, Feedback, Syllabus, Analytics & Projects"])


# --- Module 16: Fees & Receipts ---
@router.get("/fees")
async def list_fees(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(FeeRecord, User).join(User, User.id == FeeRecord.student_id).order_by(FeeRecord.due_date.desc())
    if current_user.role == "student":
        stmt = stmt.where(FeeRecord.student_id == current_user.id)
    elif current_user.role == "parent":
        ward_ids = await get_linked_student_ids(db, current_user.id)
        if not ward_ids:
            return []
        stmt = stmt.where(FeeRecord.student_id.in_(ward_ids))
    elif current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Access denied.")

    rows = (await db.execute(stmt)).all()
    return [
        {
            "id": str(f.id),
            "student_name": u.full_name,
            "fee_head": f.fee_head,
            "amount_due": f.amount_due,
            "amount_paid": f.amount_paid,
            "due_date": f.due_date.isoformat(),
            "status": f.status,
            "receipt_number": f.receipt_number,
            "paid_at": f.paid_at.isoformat() if f.paid_at else None,
        }
        for f, u in rows
    ]


@router.post("/fees/{fee_id}/mark-paid")
async def mark_fee_paid(
    fee_id: uuid.UUID,
    current_user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
):
    f = (await db.execute(select(FeeRecord).where(FeeRecord.id == fee_id))).scalar_one_or_none()
    if not f:
        raise HTTPException(status_code=404, detail="Fee record not found.")
    f.amount_paid = f.amount_due
    f.status = "paid"
    f.paid_at = datetime.now(timezone.utc)
    if not f.receipt_number:
        f.receipt_number = f"GL-REC-{str(f.id)[:8].upper()}"
    await db.commit()
    return {"status": "paid", "receipt_number": f.receipt_number}


# --- Module 17: Anonymous Feedback ---
class FeedbackSubmitInput(BaseModel):
    subject_id: uuid.UUID
    answers: dict[str, int | str]


@router.get("/feedback/forms")
async def list_feedback_forms(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(FeedbackForm).where(FeedbackForm.is_active.is_(True)))
    forms = list(res.scalars().all())
    return [
        {
            "id": str(fm.id),
            "title": fm.title,
            "questions": fm.questions,
        }
        for fm in forms
    ]


@router.post("/feedback/forms/{form_id}/submit", status_code=status.HTTP_201_CREATED)
async def submit_anonymous_feedback(
    form_id: uuid.UUID,
    payload: FeedbackSubmitInput,
    current_user: User = Depends(require_roles("student")),
    db: AsyncSession = Depends(get_db),
):
    """Stores a one-way hash to block duplicate submissions without saving student_id."""
    digest = hashlib.sha256(f"{form_id}:{payload.subject_id}:{current_user.id}".encode("utf-8")).hexdigest()
    resp = FeedbackResponse(
        form_id=form_id,
        subject_id=payload.subject_id,
        answers=payload.answers,
        submission_hash=digest,
    )
    db.add(resp)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(status_code=409, detail="You have already submitted feedback for this subject.") from exc
    return {"message": "Anonymous feedback recorded."}


@router.get("/feedback/forms/{form_id}/summary")
async def get_feedback_summary(
    form_id: uuid.UUID,
    current_user: User = Depends(require_roles("admin", "teacher")),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(FeedbackResponse, Subject)
        .join(Subject, Subject.id == FeedbackResponse.subject_id)
        .where(FeedbackResponse.form_id == form_id)
    )
    rows = res.all()
    counts: dict[str, int] = {}
    for _, subj in rows:
        key = f"{subj.code} — {subj.name}"
        counts[key] = counts.get(key, 0) + 1
    return {"total_responses": len(rows), "by_subject": counts}


# --- Module 18: Syllabus Progress ---
class SyllabusUpdateInput(BaseModel):
    completed_hours: int = Field(ge=0)
    status: str  # not_started | in_progress | completed


@router.get("/syllabus/units")
async def list_syllabus_units(
    subject_id: uuid.UUID | None = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = (
        select(SyllabusUnit, Subject)
        .join(Subject, Subject.id == SyllabusUnit.subject_id)
        .order_by(Subject.code, SyllabusUnit.unit_number)
    )
    if subject_id:
        stmt = stmt.where(SyllabusUnit.subject_id == subject_id)
    rows = (await db.execute(stmt)).all()
    return [
        {
            "id": str(u.id),
            "subject_id": str(u.subject_id),
            "subject_code": s.code,
            "subject_name": s.name,
            "unit_number": u.unit_number,
            "title": u.title,
            "planned_hours": u.planned_hours,
            "completed_hours": u.completed_hours,
            "status": u.status,
        }
        for u, s in rows
    ]


@router.patch("/syllabus/units/{unit_id}")
async def update_syllabus_unit(
    unit_id: uuid.UUID,
    payload: SyllabusUpdateInput,
    current_user: User = Depends(require_roles("admin", "teacher")),
    db: AsyncSession = Depends(get_db),
):
    unit = (await db.execute(select(SyllabusUnit).where(SyllabusUnit.id == unit_id))).scalar_one_or_none()
    if not unit:
        raise HTTPException(status_code=404, detail="Syllabus unit not found.")
    unit.completed_hours = payload.completed_hours
    unit.status = payload.status
    await db.commit()
    return {"status": unit.status, "completed_hours": unit.completed_hours}


# --- Module 19: Analytics & At-Risk Students ---
@router.get("/analytics/at-risk")
async def get_at_risk_students(
    current_user: User = Depends(require_roles("admin", "teacher")),
    db: AsyncSession = Depends(get_db),
):
    students = list((await db.execute(select(User).where(User.role == "student", User.is_active.is_(True)))).scalars().all())
    at_risk = []
    for stu in students:
        recs = list(
            (await db.execute(select(AttendanceRecord).where(AttendanceRecord.student_id == stu.id))).scalars().all()
        )
        total = len(recs)
        attended = sum(1 for r in recs if r.status in {"present", "late", "excused"})
        att_pct = round((attended / total) * 100.0, 2) if total > 0 else 100.0

        marks = list((await db.execute(select(ExamMark).where(ExamMark.student_id == stu.id))).scalars().all())
        avg_marks = round(sum(m.total_marks for m in marks) / len(marks), 2) if marks else None

        reasons = []
        if total > 0 and att_pct < 75.0:
            reasons.append(f"Attendance {att_pct}% (<75%)")
        if avg_marks is not None and avg_marks < 40.0:
            reasons.append(f"Low Exam Avg {avg_marks}%")

        if reasons:
            at_risk.append(
                {
                    "student_id": str(stu.id),
                    "full_name": stu.full_name,
                    "email": stu.email,
                    "attendance_pct": att_pct,
                    "avg_marks": avg_marks,
                    "reasons": reasons,
                }
            )
    return {
        "total_students_evaluated": len(students),
        "at_risk_count": len(at_risk),
        "students": at_risk,
    }


# --- Module 20: Projects & Internships ---
class ProjectCreate(BaseModel):
    entry_type: str = "project"
    title: str = Field(min_length=2, max_length=200)
    organization: str | None = None
    start_date: date
    end_date: date | None = None


@router.get("/projects")
async def list_projects(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = (
        select(ProjectInternship, User)
        .join(User, User.id == ProjectInternship.student_id)
        .order_by(ProjectInternship.start_date.desc())
    )
    if current_user.role == "student":
        stmt = stmt.where(ProjectInternship.student_id == current_user.id)
    elif current_user.role == "parent":
        ward_ids = await get_linked_student_ids(db, current_user.id)
        if not ward_ids:
            return []
        stmt = stmt.where(ProjectInternship.student_id.in_(ward_ids))

    rows = (await db.execute(stmt)).all()
    return [
        {
            "id": str(p.id),
            "student_name": u.full_name,
            "entry_type": p.entry_type,
            "title": p.title,
            "organization": p.organization,
            "start_date": p.start_date.isoformat(),
            "end_date": p.end_date.isoformat() if p.end_date else None,
            "status": p.status,
            "grade": p.grade,
        }
        for p, u in rows
    ]


@router.post("/projects", status_code=status.HTTP_201_CREATED)
async def create_project(
    payload: ProjectCreate,
    current_user: User = Depends(require_roles("student")),
    db: AsyncSession = Depends(get_db),
):
    p = ProjectInternship(student_id=current_user.id, **payload.model_dump())
    db.add(p)
    await db.commit()
    await db.refresh(p)
    return {"id": str(p.id)}
