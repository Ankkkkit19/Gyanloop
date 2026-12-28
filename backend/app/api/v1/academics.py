import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import ensure_teacher_assigned, get_current_user, get_linked_student_ids, require_roles
from app.core.database import get_db
from app.models.academic import (
    Course,
    Department,
    Enrollment,
    Section,
    StudentProfile,
    Subject,
    TeacherAssignment,
)
from app.models.user import User

router = APIRouter(tags=["Academics & Dashboard"])


@router.get("/dashboard/summary")
async def get_dashboard_summary(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if current_user.role == "admin":
        dept_count = (await db.execute(select(func.count(Department.id)))).scalar_one()
        course_count = (await db.execute(select(func.count(Course.id)))).scalar_one()
        subject_count = (await db.execute(select(func.count(Subject.id)))).scalar_one()
        student_count = (
            await db.execute(select(func.count(User.id)).where(User.role == "student", User.is_active.is_(True)))
        ).scalar_one()
        teacher_count = (
            await db.execute(select(func.count(User.id)).where(User.role == "teacher", User.is_active.is_(True)))
        ).scalar_one()
        return {
            "role": "admin",
            "cards": [
                {"label": "Departments", "value": dept_count},
                {"label": "Courses", "value": course_count},
                {"label": "Subjects", "value": subject_count},
                {"label": "Active Students", "value": student_count},
                {"label": "Active Teachers", "value": teacher_count},
            ],
        }

    if current_user.role == "teacher":
        assigned_count = (
            await db.execute(
                select(func.count(TeacherAssignment.id)).where(TeacherAssignment.teacher_id == current_user.id)
            )
        ).scalar_one()
        return {
            "role": "teacher",
            "cards": [
                {"label": "Assigned Classes", "value": assigned_count},
                {"label": "Pending Attendance", "value": 0},
                {"label": "Assignments to Grade", "value": 0},
            ],
        }

    if current_user.role == "student":
        enrolled_count = (
            await db.execute(
                select(func.count(Enrollment.id)).where(
                    Enrollment.student_id == current_user.id, Enrollment.status == "active"
                )
            )
        ).scalar_one()
        return {
            "role": "student",
            "cards": [
                {"label": "Enrolled Subjects", "value": enrolled_count},
                {"label": "Overall Attendance", "value": "—"},
                {"label": "Pending Homework", "value": 0},
            ],
        }

    # Parent (read-only)
    ward_ids = await get_linked_student_ids(db, current_user.id)
    return {
        "role": "parent",
        "cards": [
            {"label": "Linked Students", "value": len(ward_ids)},
            {"label": "Attendance Alerts", "value": 0},
        ],
    }


@router.get("/academics/my-subjects")
async def get_my_subjects(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if current_user.role == "admin":
        res = await db.execute(select(Subject).order_by(Subject.code))
        return [
            {
                "subject_id": str(s.id),
                "code": s.code,
                "name": s.name,
                "credits": s.credits,
                "attendance_threshold_pct": s.attendance_threshold_pct,
                "section_id": None,
                "section_name": "All Sections",
            }
            for s in res.scalars().all()
        ]

    if current_user.role == "teacher":
        res = await db.execute(
            select(Subject, Section)
            .join(TeacherAssignment, TeacherAssignment.subject_id == Subject.id)
            .join(Section, Section.id == TeacherAssignment.section_id)
            .where(TeacherAssignment.teacher_id == current_user.id)
            .order_by(Subject.code)
        )
        return [
            {
                "subject_id": str(s.id),
                "code": s.code,
                "name": s.name,
                "credits": s.credits,
                "attendance_threshold_pct": s.attendance_threshold_pct,
                "section_id": str(sec.id),
                "section_name": sec.name,
            }
            for s, sec in res.all()
        ]

    if current_user.role == "student":
        res = await db.execute(
            select(Subject, Section)
            .join(Enrollment, Enrollment.subject_id == Subject.id)
            .join(Section, Section.id == Enrollment.section_id)
            .where(Enrollment.student_id == current_user.id, Enrollment.status == "active")
            .order_by(Subject.code)
        )
        return [
            {
                "subject_id": str(s.id),
                "code": s.code,
                "name": s.name,
                "credits": s.credits,
                "attendance_threshold_pct": s.attendance_threshold_pct,
                "section_id": str(sec.id),
                "section_name": sec.name,
            }
            for s, sec in res.all()
        ]

    # Parent: subjects of linked wards
    ward_ids = await get_linked_student_ids(db, current_user.id)
    if not ward_ids:
        return []
    res = await db.execute(
        select(Subject, Section, User)
        .join(Enrollment, Enrollment.subject_id == Subject.id)
        .join(Section, Section.id == Enrollment.section_id)
        .join(User, User.id == Enrollment.student_id)
        .where(Enrollment.student_id.in_(ward_ids), Enrollment.status == "active")
        .order_by(Subject.code)
    )
    return [
        {
            "subject_id": str(s.id),
            "code": s.code,
            "name": s.name,
            "credits": s.credits,
            "attendance_threshold_pct": s.attendance_threshold_pct,
            "section_id": str(sec.id),
            "section_name": sec.name,
            "student_name": stu.full_name,
        }
        for s, sec, stu in res.all()
    ]


@router.get("/academics/roster")
async def get_class_roster(
    subject_id: uuid.UUID,
    section_id: uuid.UUID,
    current_user: User = Depends(require_roles("admin", "teacher")),
    db: AsyncSession = Depends(get_db),
):
    if current_user.role == "teacher":
        await ensure_teacher_assigned(db, current_user.id, subject_id, section_id)

    res = await db.execute(
        select(User, StudentProfile)
        .join(Enrollment, Enrollment.student_id == User.id)
        .outerjoin(StudentProfile, StudentProfile.user_id == User.id)
        .where(Enrollment.subject_id == subject_id, Enrollment.section_id == section_id, Enrollment.status == "active")
        .order_by(StudentProfile.roll_number, User.full_name)
    )
    return [
        {
            "student_id": str(u.id),
            "full_name": u.full_name,
            "email": u.email,
            "roll_number": prof.roll_number if prof else None,
        }
        for u, prof in res.all()
    ]
