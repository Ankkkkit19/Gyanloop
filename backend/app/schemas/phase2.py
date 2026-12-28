from datetime import date, datetime
from typing import Literal
import uuid
from pydantic import BaseModel, ConfigDict, Field


# --- Attendance ---
class AttendanceEntryInput(BaseModel):
    student_id: uuid.UUID
    status: Literal["present", "absent", "late", "excused"]
    remarks: str | None = Field(default=None, max_length=200)


class AttendanceSessionCreate(BaseModel):
    subject_id: uuid.UUID
    section_id: uuid.UUID
    session_date: date
    slot_label: str = Field(default="Lecture 1", max_length=40)
    topic_covered: str | None = Field(default=None, max_length=200)
    records: list[AttendanceEntryInput] = Field(min_length=1)


class AttendanceRecordEdit(BaseModel):
    status: Literal["present", "absent", "late", "excused"]
    reason: str = Field(min_length=3, max_length=255)
    remarks: str | None = Field(default=None, max_length=200)


class AttendanceSummaryItem(BaseModel):
    student_id: uuid.UUID
    student_name: str
    subject_id: uuid.UUID
    subject_code: str
    subject_name: str
    total_sessions: int
    attended_sessions: int
    percentage: float
    threshold_pct: int
    below_threshold: bool


# --- Assignments ---
class AssignmentCreate(BaseModel):
    subject_id: uuid.UUID
    section_id: uuid.UUID
    title: str = Field(min_length=2, max_length=200)
    description: str = Field(min_length=2)
    due_at: datetime
    max_marks: int = Field(default=20, ge=1, le=200)
    allow_resubmission: bool = True


class AssignmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    subject_id: uuid.UUID
    section_id: uuid.UUID
    teacher_id: uuid.UUID
    title: str
    description: str
    due_at: datetime
    max_marks: int
    allow_resubmission: bool
    created_at: datetime


class SubmissionGradeInput(BaseModel):
    marks_awarded: float = Field(ge=0)
    feedback: str | None = None
    request_resubmission: bool = False


class SubmissionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    assignment_id: uuid.UUID
    student_id: uuid.UUID
    attempt_no: int
    file_name: str
    notes: str | None = None
    submitted_at: datetime
    is_late: bool
    marks_awarded: float | None = None
    feedback: str | None = None
    status: str


# --- Exams & Results ---
class ExamCreate(BaseModel):
    semester_id: uuid.UUID
    name: str = Field(min_length=2, max_length=120)
    exam_type: Literal["internal", "external", "practical"] = "external"
    start_date: date
    end_date: date


class ExamOut(ExamCreate):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    is_published: bool


class MarkEntryInput(BaseModel):
    student_id: uuid.UUID
    internal_marks: float = Field(ge=0)
    external_marks: float = Field(ge=0)
    is_absent: bool = False


class BulkMarksInput(BaseModel):
    subject_id: uuid.UUID
    section_id: uuid.UUID
    entries: list[MarkEntryInput] = Field(min_length=1)


class MarkOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    exam_id: uuid.UUID
    subject_id: uuid.UUID
    student_id: uuid.UUID
    internal_marks: float
    external_marks: float
    total_marks: float
    grade_letter: str
    grade_points: float
    is_absent: bool
