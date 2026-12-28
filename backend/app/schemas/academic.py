from datetime import datetime
from typing import Literal
import uuid
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class DepartmentCreate(BaseModel):
    code: str = Field(min_length=2, max_length=20)
    name: str = Field(min_length=2, max_length=150)
    description: str | None = None


class DepartmentOut(DepartmentCreate):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    created_at: datetime


class CourseCreate(BaseModel):
    department_id: uuid.UUID
    code: str = Field(min_length=2, max_length=30)
    name: str = Field(min_length=2, max_length=150)
    duration_semesters: int = Field(default=8, ge=1, le=12)


class CourseOut(CourseCreate):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    created_at: datetime


class SemesterCreate(BaseModel):
    course_id: uuid.UUID
    number: int = Field(ge=1, le=12)
    name: str = Field(min_length=2, max_length=80)
    academic_year: str = Field(min_length=4, max_length=20)
    is_current: bool = False


class SemesterOut(SemesterCreate):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID


class SectionCreate(BaseModel):
    semester_id: uuid.UUID
    name: str = Field(min_length=1, max_length=30)
    capacity: int = Field(default=60, ge=1, le=300)


class SectionOut(SectionCreate):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID


class SubjectCreate(BaseModel):
    semester_id: uuid.UUID
    code: str = Field(min_length=2, max_length=30)
    name: str = Field(min_length=2, max_length=150)
    credits: int = Field(default=4, ge=1, le=10)
    internal_max_marks: int = Field(default=30, ge=0, le=100)
    external_max_marks: int = Field(default=70, ge=0, le=100)
    attendance_threshold_pct: int = Field(default=75, ge=0, le=100)


class SubjectOut(SubjectCreate):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID


class AdminUserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=150)
    role: Literal["admin", "teacher", "student", "parent"]
    password: str = Field(min_length=8, max_length=128)
    phone: str | None = None
    roll_number: str | None = None
    admission_year: int | None = None
    section_id: uuid.UUID | None = None
    guardian_name: str | None = None


class AdminUserUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    phone: str | None = None
    is_active: bool | None = None


class TeacherAssignmentCreate(BaseModel):
    teacher_id: uuid.UUID
    subject_id: uuid.UUID
    section_id: uuid.UUID


class TeacherAssignmentOut(TeacherAssignmentCreate):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID


class EnrollmentCreate(BaseModel):
    student_id: uuid.UUID
    subject_id: uuid.UUID
    section_id: uuid.UUID
    status: Literal["active", "dropped", "completed"] = "active"


class EnrollmentOut(EnrollmentCreate):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID


class ParentLinkCreate(BaseModel):
    parent_id: uuid.UUID
    student_id: uuid.UUID
    relationship_label: str = Field(default="Guardian", max_length=40)


class CSVImportResult(BaseModel):
    created: int
    skipped: int
    errors: list[str]


class PublicAnnouncementOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    title: str
    summary: str
    category: str
    is_ticker: bool
    created_at: datetime


class PublicSearchResponse(BaseModel):
    courses: list[CourseOut]
    subjects: list[SubjectOut]
    announcements: list[PublicAnnouncementOut]
