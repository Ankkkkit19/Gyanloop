from datetime import datetime, timezone
import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import ensure_teacher_assigned, get_current_user, require_roles
from app.core.database import get_db
from app.models.academic import Enrollment, Subject
from app.models.phase4 import QuestionBank, Quiz, QuizAttempt, QuizQuestion
from app.models.user import User

router = APIRouter(tags=["Quizzes & Question Bank"])


class QuestionCreate(BaseModel):
    subject_id: uuid.UUID
    unit_number: int = Field(default=1, ge=1)
    question_text: str = Field(min_length=3)
    options: list[str] = Field(min_length=2, max_length=6)
    correct_option_index: int = Field(ge=0)
    marks: int = Field(default=1, ge=1)
    difficulty: str = "medium"


class QuizCreate(BaseModel):
    subject_id: uuid.UUID
    section_id: uuid.UUID
    title: str = Field(min_length=2, max_length=200)
    duration_minutes: int = Field(default=15, ge=1, le=180)
    question_ids: list[uuid.UUID] = Field(min_length=1)


class QuizSubmitInput(BaseModel):
    attempt_id: uuid.UUID
    answers: dict[str, int]  # question_id -> selected_option_index


@router.get("/question-bank")
async def list_questions(
    subject_id: uuid.UUID | None = None,
    current_user: User = Depends(require_roles("admin", "teacher")),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(QuestionBank).order_by(QuestionBank.unit_number)
    if subject_id:
        stmt = stmt.where(QuestionBank.subject_id == subject_id)
    if current_user.role == "teacher":
        stmt = stmt.where(QuestionBank.teacher_id == current_user.id)
    res = await db.execute(stmt)
    return [
        {
            "id": str(q.id),
            "subject_id": str(q.subject_id),
            "unit_number": q.unit_number,
            "question_text": q.question_text,
            "options": q.options,
            "correct_option_index": q.correct_option_index,
            "marks": q.marks,
        }
        for q in res.scalars().all()
    ]


@router.post("/question-bank", status_code=status.HTTP_201_CREATED)
async def create_question(
    payload: QuestionCreate,
    current_user: User = Depends(require_roles("admin", "teacher")),
    db: AsyncSession = Depends(get_db),
):
    if payload.correct_option_index >= len(payload.options):
        raise HTTPException(status_code=400, detail="correct_option_index out of range.")
    q = QuestionBank(teacher_id=current_user.id, **payload.model_dump())
    db.add(q)
    await db.commit()
    await db.refresh(q)
    return {"id": str(q.id)}


@router.get("/quizzes")
async def list_quizzes(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Quiz, Subject).join(Subject, Subject.id == Quiz.subject_id).order_by(Quiz.created_at.desc())
    if current_user.role == "teacher":
        stmt = stmt.where(Quiz.teacher_id == current_user.id)
    elif current_user.role == "student":
        enr = select(Enrollment.subject_id).where(
            Enrollment.student_id == current_user.id, Enrollment.status == "active"
        )
        stmt = stmt.where(Quiz.subject_id.in_(enr), Quiz.is_published.is_(True))

    rows = (await db.execute(stmt)).all()
    items = []
    for qz, subj in rows:
        my_attempt = None
        if current_user.role == "student":
            att = (
                await db.execute(
                    select(QuizAttempt)
                    .where(QuizAttempt.quiz_id == qz.id, QuizAttempt.student_id == current_user.id)
                    .order_by(QuizAttempt.created_at.desc())
                    .limit(1)
                )
            ).scalar_one_or_none()
            if att:
                my_attempt = {"score": att.score, "max_score": att.max_score, "status": att.status}
        items.append(
            {
                "id": str(qz.id),
                "subject_code": subj.code,
                "subject_name": subj.name,
                "title": qz.title,
                "duration_minutes": qz.duration_minutes,
                "my_attempt": my_attempt,
            }
        )
    return items


@router.post("/quizzes", status_code=status.HTTP_201_CREATED)
async def create_quiz(
    payload: QuizCreate,
    current_user: User = Depends(require_roles("admin", "teacher")),
    db: AsyncSession = Depends(get_db),
):
    if current_user.role == "teacher":
        await ensure_teacher_assigned(db, current_user.id, payload.subject_id, payload.section_id)
    qz = Quiz(
        subject_id=payload.subject_id,
        section_id=payload.section_id,
        teacher_id=current_user.id,
        title=payload.title.strip(),
        duration_minutes=payload.duration_minutes,
    )
    db.add(qz)
    await db.flush()
    for idx, qid in enumerate(payload.question_ids):
        db.add(QuizQuestion(quiz_id=qz.id, question_id=qid, order_index=idx))
    await db.commit()
    return {"id": str(qz.id)}


@router.post("/quizzes/{quiz_id}/start")
async def start_quiz(
    quiz_id: uuid.UUID,
    current_user: User = Depends(require_roles("student")),
    db: AsyncSession = Depends(get_db),
):
    qz = (await db.execute(select(Quiz).where(Quiz.id == quiz_id))).scalar_one_or_none()
    if not qz:
        raise HTTPException(status_code=404, detail="Quiz not found.")

    q_rows = (
        await db.execute(
            select(QuestionBank)
            .join(QuizQuestion, QuizQuestion.question_id == QuestionBank.id)
            .where(QuizQuestion.quiz_id == quiz_id)
            .order_by(QuizQuestion.order_index)
        )
    ).scalars().all()

    max_score = sum(q.marks for q in q_rows)
    attempt = QuizAttempt(quiz_id=quiz_id, student_id=current_user.id, max_score=float(max_score))
    db.add(attempt)
    await db.commit()
    await db.refresh(attempt)

    return {
        "attempt_id": str(attempt.id),
        "duration_minutes": qz.duration_minutes,
        "questions": [
            {
                "id": str(q.id),
                "question_text": q.question_text,
                "options": q.options,
                "marks": q.marks,
            }
            for q in q_rows
        ],
    }


@router.post("/quizzes/{quiz_id}/submit")
async def submit_quiz(
    quiz_id: uuid.UUID,
    payload: QuizSubmitInput,
    current_user: User = Depends(require_roles("student")),
    db: AsyncSession = Depends(get_db),
):
    attempt = (
        await db.execute(
            select(QuizAttempt).where(
                QuizAttempt.id == payload.attempt_id,
                QuizAttempt.quiz_id == quiz_id,
                QuizAttempt.student_id == current_user.id,
            )
        )
    ).scalar_one_or_none()
    if not attempt:
        raise HTTPException(status_code=404, detail="Quiz attempt not found.")

    q_rows = (
        await db.execute(
            select(QuestionBank)
            .join(QuizQuestion, QuizQuestion.question_id == QuestionBank.id)
            .where(QuizQuestion.quiz_id == quiz_id)
        )
    ).scalars().all()

    score = 0.0
    for q in q_rows:
        selected = payload.answers.get(str(q.id))
        if selected is not None and selected == q.correct_option_index:
            score += q.marks

    attempt.answers = payload.answers
    attempt.score = score
    attempt.submitted_at = datetime.now(timezone.utc)
    attempt.status = "submitted"
    await db.commit()
    return {"score": score, "max_score": attempt.max_score, "status": "submitted"}
