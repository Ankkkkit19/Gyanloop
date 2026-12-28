import uuid
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import ensure_teacher_assigned, get_current_user, get_linked_student_ids, require_roles
from app.core.database import get_db
from app.models.academic import Semester, Subject
from app.models.phase2 import Exam, ExamMark
from app.models.user import User
from app.schemas.phase2 import BulkMarksInput, ExamCreate, ExamOut, MarkOut
from app.services.audit import record_audit
from app.services.grading import compute_grade

router = APIRouter(prefix="/exams", tags=["Exams & Results"])


@router.get("", response_model=list[ExamOut])
async def list_exams(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Exam).order_by(Exam.start_date.desc())
    if current_user.role in {"student", "parent"}:
        stmt = stmt.where(Exam.is_published.is_(True))
    res = await db.execute(stmt)
    return list(res.scalars().all())


@router.post("", response_model=ExamOut, status_code=status.HTTP_201_CREATED)
async def create_exam(
    payload: ExamCreate,
    current_user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
):
    exam = Exam(**payload.model_dump())
    db.add(exam)
    await db.commit()
    await db.refresh(exam)
    return exam


@router.post("/{exam_id}/publish", response_model=ExamOut)
async def toggle_publish_exam(
    request: Request,
    exam_id: uuid.UUID,
    publish: bool = True,
    current_user: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(Exam).where(Exam.id == exam_id))
    exam = res.scalar_one_or_none()
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found.")

    before = exam.is_published
    exam.is_published = publish
    await record_audit(
        db,
        actor_id=current_user.id,
        action="exam.publish_toggle",
        entity_type="exam",
        entity_id=str(exam.id),
        before_data={"is_published": before},
        after_data={"is_published": publish},
        request=request,
    )
    await db.commit()
    await db.refresh(exam)
    return exam


@router.post("/{exam_id}/marks/bulk", response_model=list[MarkOut])
async def enter_bulk_marks(
    request: Request,
    exam_id: uuid.UUID,
    payload: BulkMarksInput,
    current_user: User = Depends(require_roles("admin", "teacher")),
    db: AsyncSession = Depends(get_db),
):
    exam_res = await db.execute(select(Exam).where(Exam.id == exam_id))
    exam = exam_res.scalar_one_or_none()
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found.")

    subj_res = await db.execute(select(Subject).where(Subject.id == payload.subject_id))
    subject = subj_res.scalar_one_or_none()
    if not subject:
        raise HTTPException(status_code=404, detail="Subject not found.")

    if current_user.role == "teacher":
        await ensure_teacher_assigned(db, current_user.id, payload.subject_id, payload.section_id)

    max_total = subject.internal_max_marks + subject.external_max_marks
    saved: list[ExamMark] = []

    for entry in payload.entries:
        if entry.internal_marks > subject.internal_max_marks or entry.external_marks > subject.external_max_marks:
            raise HTTPException(
                status_code=400,
                detail=f"Marks exceed subject maximums ({subject.internal_max_marks} internal / {subject.external_max_marks} external).",
            )

        total = 0.0 if entry.is_absent else round(entry.internal_marks + entry.external_marks, 2)
        letter, points = compute_grade(total, max_total, is_absent=entry.is_absent)

        existing_res = await db.execute(
            select(ExamMark).where(
                ExamMark.exam_id == exam_id,
                ExamMark.subject_id == payload.subject_id,
                ExamMark.student_id == entry.student_id,
            )
        )
        mark = existing_res.scalar_one_or_none()
        if mark:
            before = {"total": mark.total_marks, "grade": mark.grade_letter}
            mark.internal_marks = entry.internal_marks
            mark.external_marks = entry.external_marks
            mark.total_marks = total
            mark.grade_letter = letter
            mark.grade_points = points
            mark.is_absent = entry.is_absent
            mark.entered_by = current_user.id
            await record_audit(
                db,
                actor_id=current_user.id,
                action="exam.marks_update",
                entity_type="exam_mark",
                entity_id=str(mark.id),
                before_data=before,
                after_data={"total": total, "grade": letter},
                request=request,
            )
        else:
            mark = ExamMark(
                exam_id=exam_id,
                subject_id=payload.subject_id,
                student_id=entry.student_id,
                internal_marks=entry.internal_marks,
                external_marks=entry.external_marks,
                total_marks=total,
                grade_letter=letter,
                grade_points=points,
                is_absent=entry.is_absent,
                entered_by=current_user.id,
            )
            db.add(mark)
            await db.flush()
            await record_audit(
                db,
                actor_id=current_user.id,
                action="exam.marks_create",
                entity_type="exam_mark",
                entity_id=str(mark.id),
                after_data={"total": total, "grade": letter},
                request=request,
            )
        saved.append(mark)

    await db.commit()
    for m in saved:
        await db.refresh(m)
    return saved


@router.get("/marksheet")
async def get_marksheet(
    student_id: uuid.UUID | None = None,
    exam_id: uuid.UUID | None = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    target_student_id = current_user.id
    if current_user.role == "student":
        target_student_id = current_user.id
    elif current_user.role == "parent":
        ward_ids = await get_linked_student_ids(db, current_user.id)
        if not ward_ids:
            return {"student": None, "cgpa": 0.0, "records": []}
        target_student_id = student_id if student_id in ward_ids else ward_ids[0]
    elif student_id:
        target_student_id = student_id

    stu_res = await db.execute(select(User).where(User.id == target_student_id))
    student = stu_res.scalar_one_or_none()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found.")

    stmt = (
        select(ExamMark, Exam, Subject, Semester)
        .join(Exam, Exam.id == ExamMark.exam_id)
        .join(Subject, Subject.id == ExamMark.subject_id)
        .join(Semester, Semester.id == Exam.semester_id)
        .where(ExamMark.student_id == target_student_id)
        .order_by(Semester.number, Subject.code)
    )
    if current_user.role in {"student", "parent"}:
        stmt = stmt.where(Exam.is_published.is_(True))
    if exam_id:
        stmt = stmt.where(ExamMark.exam_id == exam_id)

    rows = (await db.execute(stmt)).all()
    total_weighted_points = 0.0
    total_credits = 0
    records = []

    for mark, exam, subj, sem in rows:
        total_weighted_points += mark.grade_points * subj.credits
        total_credits += subj.credits
        records.append(
            {
                "exam_name": exam.name,
                "semester": sem.name,
                "subject_code": subj.code,
                "subject_name": subj.name,
                "credits": subj.credits,
                "internal_marks": mark.internal_marks,
                "external_marks": mark.external_marks,
                "total_marks": mark.total_marks,
                "max_marks": subj.internal_max_marks + subj.external_max_marks,
                "grade_letter": mark.grade_letter,
                "grade_points": mark.grade_points,
                "is_absent": mark.is_absent,
            }
        )

    cgpa = round(total_weighted_points / total_credits, 2) if total_credits > 0 else 0.0
    return {
        "student": {"id": str(student.id), "full_name": student.full_name, "email": student.email},
        "cgpa": cgpa,
        "total_credits": total_credits,
        "records": records,
    }
