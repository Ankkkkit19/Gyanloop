import uuid
from sqlalchemy import Boolean, ForeignKey, Integer, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.models.base import UUIDTimestampMixin


class Department(UUIDTimestampMixin, Base):
    __tablename__ = "departments"

    code: Mapped[str] = mapped_column(String(20), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    courses: Mapped[list["Course"]] = relationship("Course", back_populates="department", cascade="all, delete-orphan")


class Course(UUIDTimestampMixin, Base):
    __tablename__ = "courses"

    department_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("departments.id", ondelete="CASCADE"), index=True, nullable=False
    )
    code: Mapped[str] = mapped_column(String(30), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    duration_semesters: Mapped[int] = mapped_column(Integer, default=8, nullable=False)

    department: Mapped["Department"] = relationship("Department", back_populates="courses")
    semesters: Mapped[list["Semester"]] = relationship("Semester", back_populates="course", cascade="all, delete-orphan")


class Semester(UUIDTimestampMixin, Base):
    __tablename__ = "semesters"
    __table_args__ = (UniqueConstraint("course_id", "number", "academic_year", name="uq_course_sem_year"),)

    course_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("courses.id", ondelete="CASCADE"), index=True, nullable=False
    )
    number: Mapped[int] = mapped_column(Integer, nullable=False)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    academic_year: Mapped[str] = mapped_column(String(20), nullable=False)
    is_current: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    course: Mapped["Course"] = relationship("Course", back_populates="semesters")
    sections: Mapped[list["Section"]] = relationship("Section", back_populates="semester", cascade="all, delete-orphan")
    subjects: Mapped[list["Subject"]] = relationship("Subject", back_populates="semester", cascade="all, delete-orphan")


class Section(UUIDTimestampMixin, Base):
    __tablename__ = "sections"
    __table_args__ = (UniqueConstraint("semester_id", "name", name="uq_semester_section"),)

    semester_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("semesters.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(30), nullable=False)
    capacity: Mapped[int] = mapped_column(Integer, default=60, nullable=False)

    semester: Mapped["Semester"] = relationship("Semester", back_populates="sections")


class Subject(UUIDTimestampMixin, Base):
    __tablename__ = "subjects"
    __table_args__ = (UniqueConstraint("semester_id", "code", name="uq_semester_subject_code"),)

    semester_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("semesters.id", ondelete="CASCADE"), index=True, nullable=False
    )
    code: Mapped[str] = mapped_column(String(30), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    credits: Mapped[int] = mapped_column(Integer, default=4, nullable=False)
    internal_max_marks: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    external_max_marks: Mapped[int] = mapped_column(Integer, default=70, nullable=False)
    attendance_threshold_pct: Mapped[int] = mapped_column(Integer, default=75, nullable=False)

    semester: Mapped["Semester"] = relationship("Semester", back_populates="subjects")


class TeacherAssignment(UUIDTimestampMixin, Base):
    __tablename__ = "teacher_assignments"
    __table_args__ = (UniqueConstraint("teacher_id", "subject_id", "section_id", name="uq_teacher_subj_sec"),)

    teacher_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    subject_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("subjects.id", ondelete="CASCADE"), index=True, nullable=False
    )
    section_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("sections.id", ondelete="CASCADE"), index=True, nullable=False
    )


class StudentProfile(UUIDTimestampMixin, Base):
    __tablename__ = "student_profiles"

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True, nullable=False
    )
    roll_number: Mapped[str] = mapped_column(String(40), unique=True, index=True, nullable=False)
    admission_year: Mapped[int] = mapped_column(Integer, nullable=False)
    section_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("sections.id", ondelete="SET NULL"), index=True, nullable=True
    )
    guardian_name: Mapped[str | None] = mapped_column(String(150), nullable=True)

    user: Mapped["User"] = relationship("User", back_populates="student_profile")  # type: ignore[name-defined]


class Enrollment(UUIDTimestampMixin, Base):
    __tablename__ = "enrollments"
    __table_args__ = (UniqueConstraint("student_id", "subject_id", name="uq_student_subject"),)

    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    subject_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("subjects.id", ondelete="CASCADE"), index=True, nullable=False
    )
    section_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("sections.id", ondelete="CASCADE"), index=True, nullable=False
    )
    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False)  # active | dropped | completed


class PublicAnnouncement(UUIDTimestampMixin, Base):
    __tablename__ = "public_announcements"

    title: Mapped[str] = mapped_column(String(200), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(40), default="General", nullable=False)
    is_ticker: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
