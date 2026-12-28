import asyncio
from collections.abc import AsyncGenerator
from httpx import ASGITransport, AsyncClient
import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from app.core.database import Base, get_db
from app.core.rate_limit import limiter
from app.core.security import hash_password
from app.main import app
from app.models.academic import (
    Course,
    Department,
    Enrollment,
    Section,
    Semester,
    StudentProfile,
    Subject,
    TeacherAssignment,
)
from app.models.user import User

TEST_DB_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    engine = create_async_engine(TEST_DB_URL, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_maker = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    async with session_maker() as session:
        yield session

    await engine.dispose()


@pytest.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    limiter.enabled = False
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()
    limiter.enabled = True


@pytest.fixture
async def seeded_users(db_session: AsyncSession) -> dict:
    admin = User(
        email="admin@test.edu",
        full_name="Test Admin",
        role="admin",
        password_hash=hash_password("Admin@123"),
    )
    teacher = User(
        email="teacher@test.edu",
        full_name="Test Teacher",
        role="teacher",
        password_hash=hash_password("Teacher@123"),
    )
    student = User(
        email="student@test.edu",
        full_name="Test Student",
        role="student",
        password_hash=hash_password("Student@123"),
    )
    parent = User(
        email="parent@test.edu",
        full_name="Test Parent",
        role="parent",
        password_hash=hash_password("Parent@123"),
    )
    db_session.add_all([admin, teacher, student, parent])
    await db_session.flush()

    dept = Department(code="CSE", name="Computer Science")
    db_session.add(dept)
    await db_session.flush()

    course = Course(department_id=dept.id, code="BTECH", name="B.Tech CSE", duration_semesters=8)
    db_session.add(course)
    await db_session.flush()

    sem = Semester(course_id=course.id, number=1, name="Sem 1", academic_year="2026-27", is_current=True)
    db_session.add(sem)
    await db_session.flush()

    sec_a = Section(semester_id=sem.id, name="A", capacity=60)
    sec_b = Section(semester_id=sem.id, name="B", capacity=60)
    db_session.add_all([sec_a, sec_b])
    await db_session.flush()

    subj = Subject(semester_id=sem.id, code="CS101", name="Algorithms", credits=4)
    db_session.add(subj)
    await db_session.flush()

    db_session.add(StudentProfile(user_id=student.id, roll_number="ROLL001", admission_year=2026, section_id=sec_a.id))
    db_session.add(TeacherAssignment(teacher_id=teacher.id, subject_id=subj.id, section_id=sec_a.id))
    db_session.add(Enrollment(student_id=student.id, subject_id=subj.id, section_id=sec_a.id))
    await db_session.commit()

    return {
        "admin": admin,
        "teacher": teacher,
        "student": student,
        "parent": parent,
        "subject": subj,
        "section_a": sec_a,
        "section_b": sec_b,
    }
