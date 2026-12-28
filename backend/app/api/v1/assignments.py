from datetime import datetime, timezone
import uuid
from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import ensure_teacher_assigned, get_current_user, get_linked_student_ids, require_roles
from app.core.database import get_db
from app.core.storage import ALLOWED_DOC_TYPES, storage_service, validate_and_read_upload
from app.models.academic import Enrollment, Subject, TeacherAssignment
from app.models.phase2 import Assignment, AssignmentSubmission
from app.models.user import User
from app.schemas.phase2 import AssignmentCreate, AssignmentOut, SubmissionGradeInput, SubmissionOut

router = APIRouter(prefix="/assignments", tags=["Assignments"])


@router.get("", response_model=list[dict])
async def list_assignments(
    subject_id: uuid.UUID | None = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = (
        select(Assignment, Subject)
        .join(Subject, Subject.id == Assignment.subject_id)
        .order_by(Assignment.due_at.desc())
    )
    if subject_id:
        stmt = stmt.where(Assignment.subject_id == subject_id)

    if current_user.role == "teacher":
        stmt = stmt.where(Assignment.teacher_id == current_user.id)
    elif current_user.role == "student":
        enr = select(Enrollment.subject_id).where(
            Enrollment.student_id == current_user.id, Enrollment.status == "active"
        )
        stmt = stmt.where(Assignment.subject_id.in_(enr))
    elif current_user.role == "parent":
        ward_ids = await get_linked_student_ids(db, current_user.id)
        if not ward_ids:
            return []
        enr = select(Enrollment.subject_id).where(
            Enrollment.student_id.in_(ward_ids), Enrollment.status == "active"
        )
        stmt = stmt.where(Assignment.subject_id.in_(enr))

    rows = (await db.execute(stmt)).all()
    items = []
    for a, subj in rows:
        my_sub = None
        if current_user.role == "student":
            sub_res = await db.execute(
                select(AssignmentSubmission)
                .where(AssignmentSubmission.assignment_id == a.id, AssignmentSubmission.student_id == current_user.id)
                .order_by(AssignmentSubmission.attempt_no.desc())
                .limit(1)
            )
            sub_obj = sub_res.scalar_one_or_none()
            if sub_obj:
                my_sub = SubmissionOut.model_validate(sub_obj).model_dump()

        items.append(
            {
                "id": str(a.id),
                "subject_id": str(a.subject_id),
                "subject_code": subj.code,
                "subject_name": subj.name,
                "section_id": str(a.section_id),
                "title": a.title,
                "description": a.description,
                "due_at": a.due_at.isoformat(),
                "max_marks": a.max_marks,
                "allow_resubmission": a.allow_resubmission,
                "my_submission": my_sub,
            }
        )
    return items


@router.post("", response_model=AssignmentOut, status_code=status.HTTP_201_CREATED)
async def create_assignment(
    payload: AssignmentCreate,
    current_user: User = Depends(require_roles("admin", "teacher")),
    db: AsyncSession = Depends(get_db),
):
    if current_user.role == "teacher":
        await ensure_teacher_assigned(db, current_user.id, payload.subject_id, payload.section_id)

    assignment = Assignment(
        subject_id=payload.subject_id,
        section_id=payload.section_id,
        teacher_id=current_user.id,
        title=payload.title.strip(),
        description=payload.description.strip(),
        due_at=payload.due_at,
        max_marks=payload.max_marks,
        allow_resubmission=payload.allow_resubmission,
    )
    db.add(assignment)
    await db.commit()
    await db.refresh(assignment)
    return assignment


@router.post("/{assignment_id}/submit", response_model=SubmissionOut, status_code=status.HTTP_201_CREATED)
async def submit_assignment(
    assignment_id: uuid.UUID,
    notes: str | None = Form(default=None),
    file: UploadFile = File(...),
    current_user: User = Depends(require_roles("student")),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(Assignment).where(Assignment.id == assignment_id))
    assignment = res.scalar_one_or_none()
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found.")

    enr = await db.execute(
        select(Enrollment.id).where(
            Enrollment.student_id == current_user.id,
            Enrollment.subject_id == assignment.subject_id,
            Enrollment.section_id == assignment.section_id,
            Enrollment.status == "active",
        )
    )
    if not enr.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="You are not enrolled in this assignment's class.")

    max_attempt = (
        await db.execute(
            select(func.coalesce(func.max(AssignmentSubmission.attempt_no), 0)).where(
                AssignmentSubmission.assignment_id == assignment.id,
                AssignmentSubmission.student_id == current_user.id,
            )
        )
    ).scalar_one()

    if max_attempt > 0 and not assignment.allow_resubmission:
        raise HTTPException(status_code=400, detail="Resubmission is disabled for this assignment.")

    data, content_type, safe_name = await validate_and_read_upload(file, allowed_types=ALLOWED_DOC_TYPES)
    file_key = await storage_service.save_file("submissions", data, safe_name, content_type)

    now = datetime.now(timezone.utc)
    due = assignment.due_at if assignment.due_at.tzinfo else assignment.due_at.replace(tzinfo=timezone.utc)
    is_late = now > due

    submission = AssignmentSubmission(
        assignment_id=assignment.id,
        student_id=current_user.id,
        attempt_no=max_attempt + 1,
        file_key=file_key,
        file_name=safe_name,
        notes=notes,
        submitted_at=now,
        is_late=is_late,
        status="submitted",
    )
    db.add(submission)
    await db.commit()
    await db.refresh(submission)
    return submission


@router.get("/{assignment_id}/submissions")
async def list_submissions(
    assignment_id: uuid.UUID,
    current_user: User = Depends(require_roles("admin", "teacher")),
    db: AsyncSession = Depends(get_db),
):
    a_res = await db.execute(select(Assignment).where(Assignment.id == assignment_id))
    assignment = a_res.scalar_one_or_none()
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found.")
    if current_user.role == "teacher":
        await ensure_teacher_assigned(db, current_user.id, assignment.subject_id, assignment.section_id)

    res = await db.execute(
        select(AssignmentSubmission, User)
        .join(User, User.id == AssignmentSubmission.student_id)
        .where(AssignmentSubmission.assignment_id == assignment_id)
        .order_by(AssignmentSubmission.submitted_at.desc())
    )
    return [
        {
            "id": str(sub.id),
            "student_id": str(u.id),
            "student_name": u.full_name,
            "attempt_no": sub.attempt_no,
            "file_name": sub.file_name,
            "notes": sub.notes,
            "submitted_at": sub.submitted_at.isoformat(),
            "is_late": sub.is_late,
            "marks_awarded": sub.marks_awarded,
            "feedback": sub.feedback,
            "status": sub.status,
        }
        for sub, u in res.all()
    ]


@router.post("/submissions/{submission_id}/grade", response_model=SubmissionOut)
async def grade_submission(
    submission_id: uuid.UUID,
    payload: SubmissionGradeInput,
    current_user: User = Depends(require_roles("admin", "teacher")),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(AssignmentSubmission).where(AssignmentSubmission.id == submission_id))
    sub = res.scalar_one_or_none()
    if not sub:
        raise HTTPException(status_code=404, detail="Submission not found.")

    a_res = await db.execute(select(Assignment).where(Assignment.id == sub.assignment_id))
    assignment = a_res.scalar_one()
    if current_user.role == "teacher":
        await ensure_teacher_assigned(db, current_user.id, assignment.subject_id, assignment.section_id)

    if payload.marks_awarded > assignment.max_marks:
        raise HTTPException(status_code=400, detail=f"Marks cannot exceed max_marks ({assignment.max_marks}).")

    sub.marks_awarded = payload.marks_awarded
    sub.feedback = payload.feedback
    sub.graded_by = current_user.id
    sub.graded_at = datetime.now(timezone.utc)
    sub.status = "resubmit_requested" if payload.request_resubmission else "graded"
    await db.commit()
    await db.refresh(sub)
    return sub


@router.get("/submissions/{submission_id}/download")
async def download_submission_file(
    submission_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(AssignmentSubmission).where(AssignmentSubmission.id == submission_id))
    sub = res.scalar_one_or_none()
    if not sub:
        raise HTTPException(status_code=404, detail="Submission not found.")

    if current_user.role == "student" and sub.student_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied.")
    if current_user.role == "teacher":
        a_res = await db.execute(select(Assignment).where(Assignment.id == sub.assignment_id))
        assignment = a_res.scalar_one()
        await ensure_teacher_assigned(db, current_user.id, assignment.subject_id, assignment.section_id)

    data = await storage_service.read_file(sub.file_key)
    return Response(
        content=data,
        media_type="application/octet-stream",
        headers={"Content-Disposition": f'attachment; filename="{sub.file_name}"'},
    )
