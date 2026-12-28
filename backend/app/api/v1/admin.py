import csv
import io
import uuid
from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import require_roles
from app.core.database import get_db
from app.core.security import hash_password
from app.models.academic import (
    Course,
    Department,
    Enrollment,
    PublicAnnouncement,
    Section,
    Semester,
    StudentProfile,
    Subject,
    TeacherAssignment,
)
from app.models.user import ParentStudentLink, User
from app.schemas.academic import (
    AdminUserCreate,
    AdminUserUpdate,
    CourseCreate,
    CourseOut,
    CSVImportResult,
    DepartmentCreate,
    DepartmentOut,
    EnrollmentCreate,
    EnrollmentOut,
    ParentLinkCreate,
    SectionCreate,
    SectionOut,
    SemesterCreate,
    SemesterOut,
    SubjectCreate,
    SubjectOut,
    TeacherAssignmentCreate,
    TeacherAssignmentOut,
)
from app.schemas.auth import UserPublic
from app.schemas.common import PaginatedResponse
from app.services.audit import record_audit

router = APIRouter(prefix="/admin", tags=["Admin"], dependencies=[Depends(require_roles("admin"))])


# --- Departments ---
@router.get("/departments", response_model=list[DepartmentOut])
async def list_departments(db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(Department).order_by(Department.code))
    return list(res.scalars().all())


@router.post("/departments", response_model=DepartmentOut, status_code=status.HTTP_201_CREATED)
async def create_department(payload: DepartmentCreate, db: AsyncSession = Depends(get_db)):
    dept = Department(**payload.model_dump())
    db.add(dept)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(status_code=409, detail="Department code already exists.") from exc
    await db.refresh(dept)
    return dept


# --- Courses ---
@router.get("/courses", response_model=list[CourseOut])
async def list_courses(department_id: uuid.UUID | None = None, db: AsyncSession = Depends(get_db)):
    stmt = select(Course).order_by(Course.code)
    if department_id:
        stmt = stmt.where(Course.department_id == department_id)
    res = await db.execute(stmt)
    return list(res.scalars().all())


@router.post("/courses", response_model=CourseOut, status_code=status.HTTP_201_CREATED)
async def create_course(payload: CourseCreate, db: AsyncSession = Depends(get_db)):
    course = Course(**payload.model_dump())
    db.add(course)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(status_code=409, detail="Course code already exists or invalid department.") from exc
    await db.refresh(course)
    return course


# --- Semesters ---
@router.get("/semesters", response_model=list[SemesterOut])
async def list_semesters(course_id: uuid.UUID | None = None, db: AsyncSession = Depends(get_db)):
    stmt = select(Semester).order_by(Semester.number)
    if course_id:
        stmt = stmt.where(Semester.course_id == course_id)
    res = await db.execute(stmt)
    return list(res.scalars().all())


@router.post("/semesters", response_model=SemesterOut, status_code=status.HTTP_201_CREATED)
async def create_semester(payload: SemesterCreate, db: AsyncSession = Depends(get_db)):
    sem = Semester(**payload.model_dump())
    db.add(sem)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(status_code=409, detail="Semester already exists for this course/year.") from exc
    await db.refresh(sem)
    return sem


# --- Sections ---
@router.get("/sections", response_model=list[SectionOut])
async def list_sections(semester_id: uuid.UUID | None = None, db: AsyncSession = Depends(get_db)):
    stmt = select(Section).order_by(Section.name)
    if semester_id:
        stmt = stmt.where(Section.semester_id == semester_id)
    res = await db.execute(stmt)
    return list(res.scalars().all())


@router.post("/sections", response_model=SectionOut, status_code=status.HTTP_201_CREATED)
async def create_section(payload: SectionCreate, db: AsyncSession = Depends(get_db)):
    section = Section(**payload.model_dump())
    db.add(section)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(status_code=409, detail="Section already exists in this semester.") from exc
    await db.refresh(section)
    return section


# --- Subjects ---
@router.get("/subjects", response_model=list[SubjectOut])
async def list_subjects(semester_id: uuid.UUID | None = None, db: AsyncSession = Depends(get_db)):
    stmt = select(Subject).order_by(Subject.code)
    if semester_id:
        stmt = stmt.where(Subject.semester_id == semester_id)
    res = await db.execute(stmt)
    return list(res.scalars().all())


@router.post("/subjects", response_model=SubjectOut, status_code=status.HTTP_201_CREATED)
async def create_subject(payload: SubjectCreate, db: AsyncSession = Depends(get_db)):
    subject = Subject(**payload.model_dump())
    db.add(subject)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(status_code=409, detail="Subject code already exists in this semester.") from exc
    await db.refresh(subject)
    return subject


# --- Users ---
@router.get("/users", response_model=PaginatedResponse[UserPublic])
async def list_users(
    role: str | None = None,
    search: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(User)
    count_stmt = select(func.count(User.id))
    if role:
        stmt = stmt.where(User.role == role)
        count_stmt = count_stmt.where(User.role == role)
    if search:
        term = f"%{search.strip()}%"
        cond = or_(User.full_name.ilike(term), User.email.ilike(term))
        stmt = stmt.where(cond)
        count_stmt = count_stmt.where(cond)

    total = (await db.execute(count_stmt)).scalar_one()
    res = await db.execute(
        stmt.order_by(User.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    )
    items = [UserPublic.model_validate(u) for u in res.scalars().all()]
    return PaginatedResponse(items=items, total=total, page=page, page_size=page_size)


@router.post("/users", response_model=UserPublic, status_code=status.HTTP_201_CREATED)
async def create_user(
    request: Request,
    payload: AdminUserCreate,
    actor: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
):
    user = User(
        email=payload.email.lower(),
        password_hash=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        role=payload.role,
        phone=payload.phone,
    )
    db.add(user)
    try:
        await db.flush()
        if payload.role == "student":
            if not payload.roll_number:
                raise HTTPException(status_code=400, detail="roll_number is required for student users.")
            db.add(
                StudentProfile(
                    user_id=user.id,
                    roll_number=payload.roll_number.strip(),
                    admission_year=payload.admission_year or 2026,
                    section_id=payload.section_id,
                    guardian_name=payload.guardian_name,
                )
            )
        await record_audit(
            db,
            actor_id=actor.id,
            action="user.create",
            entity_type="user",
            entity_id=str(user.id),
            after_data={"email": user.email, "role": user.role},
            request=request,
        )
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(status_code=409, detail="Email or roll number already exists.") from exc
    await db.refresh(user)
    return user


@router.patch("/users/{user_id}", response_model=UserPublic)
async def update_user(user_id: uuid.UUID, payload: AdminUserUpdate, db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(User).where(User.id == user_id))
    user = res.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if payload.phone is not None:
        user.phone = payload.phone
    if payload.is_active is not None:
        user.is_active = payload.is_active
    await db.commit()
    await db.refresh(user)
    return user


# --- Teacher Assignments & Enrollments ---
@router.get("/teacher-assignments", response_model=list[TeacherAssignmentOut])
async def list_teacher_assignments(db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(TeacherAssignment))
    return list(res.scalars().all())


@router.post("/teacher-assignments", response_model=TeacherAssignmentOut, status_code=status.HTTP_201_CREATED)
async def assign_teacher(payload: TeacherAssignmentCreate, db: AsyncSession = Depends(get_db)):
    t_res = await db.execute(select(User).where(User.id == payload.teacher_id, User.role == "teacher"))
    if not t_res.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Selected user is not an active teacher.")
    assignment = TeacherAssignment(**payload.model_dump())
    db.add(assignment)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(status_code=409, detail="Teacher is already assigned to this subject & section.") from exc
    await db.refresh(assignment)
    return assignment


@router.get("/enrollments", response_model=list[EnrollmentOut])
async def list_enrollments(
    subject_id: uuid.UUID | None = None,
    section_id: uuid.UUID | None = None,
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Enrollment)
    if subject_id:
        stmt = stmt.where(Enrollment.subject_id == subject_id)
    if section_id:
        stmt = stmt.where(Enrollment.section_id == section_id)
    res = await db.execute(stmt)
    return list(res.scalars().all())


@router.post("/enrollments", response_model=EnrollmentOut, status_code=status.HTTP_201_CREATED)
async def create_enrollment(payload: EnrollmentCreate, db: AsyncSession = Depends(get_db)):
    s_res = await db.execute(select(User).where(User.id == payload.student_id, User.role == "student"))
    if not s_res.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Selected user is not a student.")
    enrollment = Enrollment(**payload.model_dump())
    db.add(enrollment)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(status_code=409, detail="Student is already enrolled in this subject.") from exc
    await db.refresh(enrollment)
    return enrollment


@router.post("/parent-links", status_code=status.HTTP_201_CREATED)
async def link_parent_student(payload: ParentLinkCreate, db: AsyncSession = Depends(get_db)):
    link = ParentStudentLink(**payload.model_dump())
    db.add(link)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(status_code=409, detail="Parent-student link already exists.") from exc
    return {"message": "Parent linked to student."}


# --- CSV Imports ---
@router.post("/users/import-csv", response_model=CSVImportResult)
async def import_users_csv(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    """Expected CSV columns: email,full_name,role,password,roll_number,admission_year"""
    if not (file.filename or "").lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Please upload a .csv file.")
    raw = await file.read()
    text = raw.decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(text))

    created = 0
    skipped = 0
    errors: list[str] = []

    for idx, row in enumerate(reader, start=2):
        email = (row.get("email") or "").strip().lower()
        full_name = (row.get("full_name") or "").strip()
        role = (row.get("role") or "").strip().lower()
        password = (row.get("password") or "Gyanloop@123").strip()
        roll_number = (row.get("roll_number") or "").strip()

        if not email or not full_name or role not in {"admin", "teacher", "student", "parent"}:
            errors.append(f"Row {idx}: invalid email, full_name, or role.")
            skipped += 1
            continue

        existing = await db.execute(select(User.id).where(User.email == email))
        if existing.scalar_one_or_none():
            skipped += 1
            continue

        user = User(
            email=email,
            full_name=full_name,
            role=role,
            password_hash=hash_password(password),
        )
        db.add(user)
        await db.flush()
        if role == "student":
            if not roll_number:
                errors.append(f"Row {idx}: student missing roll_number.")
                await db.rollback()
                skipped += 1
                continue
            db.add(
                StudentProfile(
                    user_id=user.id,
                    roll_number=roll_number,
                    admission_year=int((row.get("admission_year") or "2026").strip()),
                )
            )
        created += 1

    await db.commit()
    return CSVImportResult(created=created, skipped=skipped, errors=errors)


@router.post("/enrollments/import-csv", response_model=CSVImportResult)
async def import_enrollments_csv(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    """Expected CSV columns: student_email,subject_code,section_name,academic_year"""
    if not (file.filename or "").lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Please upload a .csv file.")
    raw = await file.read()
    text = raw.decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(text))

    created = 0
    skipped = 0
    errors: list[str] = []

    for idx, row in enumerate(reader, start=2):
        email = (row.get("student_email") or "").strip().lower()
        subj_code = (row.get("subject_code") or "").strip()
        sec_name = (row.get("section_name") or "").strip()

        u_res = await db.execute(select(User).where(User.email == email, User.role == "student"))
        student = u_res.scalar_one_or_none()
        s_res = await db.execute(select(Subject).where(Subject.code == subj_code))
        subject = s_res.scalar_one_or_none()
        if not student or not subject:
            errors.append(f"Row {idx}: student or subject not found.")
            skipped += 1
            continue

        sec_res = await db.execute(
            select(Section).where(Section.semester_id == subject.semester_id, Section.name == sec_name)
        )
        section = sec_res.scalar_one_or_none()
        if not section:
            errors.append(f"Row {idx}: section '{sec_name}' not found for subject '{subj_code}'.")
            skipped += 1
            continue

        exists = await db.execute(
            select(Enrollment.id).where(Enrollment.student_id == student.id, Enrollment.subject_id == subject.id)
        )
        if exists.scalar_one_or_none():
            skipped += 1
            continue

        db.add(Enrollment(student_id=student.id, subject_id=subject.id, section_id=section.id))
        created += 1

    await db.commit()
    return CSVImportResult(created=created, skipped=skipped, errors=errors)
