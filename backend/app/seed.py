import asyncio
from datetime import date, datetime, time, timedelta, timezone
import hashlib
from sqlalchemy import func, select
from app.core.database import AsyncSessionLocal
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
from app.models.phase2 import (
    Assignment,
    AssignmentSubmission,
    AttendanceRecord,
    AttendanceSession,
    Exam,
    ExamMark,
)
from app.models.phase3 import (
    Notice,
    Notification,
    StudyMaterial,
    TimetableSlot,
    TimetableSubstitution,
)
from app.models.phase4 import (
    AcademicEvent,
    Conversation,
    DoubtReply,
    DoubtThread,
    FeeRecord,
    FeedbackForm,
    FeedbackResponse,
    LeaveApplication,
    Message,
    ProjectInternship,
    QuestionBank,
    Quiz,
    QuizAttempt,
    QuizQuestion,
    SyllabusUnit,
)
from app.models.user import ParentStudentLink, User
from app.services.grading import compute_grade

FIRST_NAMES = [
    "Ananya", "Rohan", "Zara", "Aditya", "Priya", "Kabir", "Ishita", "Vivaan",
    "Sneha", "Arjun", "Meera", "Siddharth", "Neha", "Karan", "Pooja", "Rahul",
    "Divya", "Nikhil", "Tanvi", "Aryan", "Riya", "Dev", "Shreya", "Harsh",
    "Kriti", "Manav", "Nandini", "Pranav", "Sanya", "Varun",
]
LAST_NAMES = [
    "Verma", "Patel", "Khan", "Sharma", "Nair", "Mehta", "Gupta", "Reddy",
    "Joshi", "Kapoor", "Desai", "Bhat", "Malhotra", "Singh", "Kulkarni", "Rao",
]


async def seed() -> None:
    async with AsyncSessionLocal() as db:
        student_count = (
            await db.execute(select(func.count(User.id)).where(User.role == "student"))
        ).scalar_one()
        if student_count >= 50:
            print("Rich seed data already present. Skipping.")
            return

        # 1. Core Users (Admin, 5 Teachers, 55 Students, 3 Parents)
        admin = User(
            email="admin@gyanloop.edu",
            full_name="Dr. Meera Kulkarni",
            role="admin",
            password_hash=hash_password("Admin@123"),
            phone="+91-9810000001",
        )

        teacher_pass = hash_password("Teacher@123")
        teachers = [
            User(email="prof.sharma@gyanloop.edu", full_name="Prof. Aarav Sharma", role="teacher", password_hash=teacher_pass),
            User(email="prof.iyer@gyanloop.edu", full_name="Prof. Kavya Iyer", role="teacher", password_hash=teacher_pass),
            User(email="prof.menon@gyanloop.edu", full_name="Prof. Vikram Menon", role="teacher", password_hash=teacher_pass),
            User(email="prof.chatterjee@gyanloop.edu", full_name="Prof. Anindita Chatterjee", role="teacher", password_hash=teacher_pass),
            User(email="prof.bose@gyanloop.edu", full_name="Prof. Subhashis Bose", role="teacher", password_hash=teacher_pass),
        ]

        student_pass = hash_password("Student@123")
        students: list[User] = []
        for i in range(55):
            if i == 0:
                email, name = "ananya.verma@gyanloop.edu", "Ananya Verma"
            elif i == 1:
                email, name = "rohan.patel@gyanloop.edu", "Rohan Patel"
            elif i == 2:
                email, name = "zara.khan@gyanloop.edu", "Zara Khan"
            else:
                fn = FIRST_NAMES[i % len(FIRST_NAMES)]
                ln = LAST_NAMES[(i // len(FIRST_NAMES) + i) % len(LAST_NAMES)]
                name = f"{fn} {ln}"
                email = f"{fn.lower()}.{ln.lower()}.{i+1}@gyanloop.edu"
            students.append(
                User(email=email, full_name=name, role="student", password_hash=student_pass)
            )

        parent_pass = hash_password("Parent@123")
        parents = [
            User(email="rajesh.verma@gyanloop.edu", full_name="Rajesh Verma", role="parent", password_hash=parent_pass),
            User(email="sunita.patel@gyanloop.edu", full_name="Sunita Patel", role="parent", password_hash=parent_pass),
            User(email="imran.khan@gyanloop.edu", full_name="Imran Khan", role="parent", password_hash=parent_pass),
        ]

        db.add(admin)
        db.add_all(teachers)
        db.add_all(students)
        db.add_all(parents)
        await db.flush()

        # 2. Departments, Courses, Semesters, Sections
        dept_cse = Department(code="CSE", name="Computer Science & Engineering", description="Computing & AI programs.")
        dept_ece = Department(code="ECE", name="Electronics & Communication", description="VLSI, Embedded & Signal Processing.")
        dept_math = Department(code="MATH", name="Applied Mathematics", description="Discrete Math, Linear Algebra & Probability.")
        db.add_all([dept_cse, dept_ece, dept_math])
        await db.flush()

        course_cse = Course(department_id=dept_cse.id, code="BTECH-CSE", name="B.Tech Computer Science", duration_semesters=8)
        course_ece = Course(department_id=dept_ece.id, code="BTECH-ECE", name="B.Tech Electronics & Comm.", duration_semesters=8)
        db.add_all([course_cse, course_ece])
        await db.flush()

        sem4 = Semester(course_id=course_cse.id, number=4, name="Semester 4", academic_year="2026-27", is_current=True)
        sem4_ece = Semester(course_id=course_ece.id, number=4, name="Semester 4 (ECE)", academic_year="2026-27", is_current=True)
        db.add_all([sem4, sem4_ece])
        await db.flush()

        sec_a = Section(semester_id=sem4.id, name="A", capacity=60)
        sec_b = Section(semester_id=sem4.id, name="B", capacity=60)
        sec_ece_a = Section(semester_id=sem4_ece.id, name="A", capacity=60)
        db.add_all([sec_a, sec_b, sec_ece_a])
        await db.flush()

        # 3. 10 Subjects
        subjects = [
            Subject(semester_id=sem4.id, code="CS401", name="Design & Analysis of Algorithms", credits=4),
            Subject(semester_id=sem4.id, code="CS402", name="Database Management Systems", credits=4),
            Subject(semester_id=sem4.id, code="CS403", name="Operating Systems", credits=4),
            Subject(semester_id=sem4.id, code="CS404", name="Computer Networks", credits=3),
            Subject(semester_id=sem4.id, code="CS405", name="Software Engineering", credits=3),
            Subject(semester_id=sem4.id, code="CS406", name="Theory of Computation", credits=3),
            Subject(semester_id=sem4.id, code="CS407", name="Artificial Intelligence", credits=4),
            Subject(semester_id=sem4.id, code="MA401", name="Probability & Statistics", credits=3),
            Subject(semester_id=sem4_ece.id, code="EC401", name="Digital Signal Processing", credits=4),
            Subject(semester_id=sem4_ece.id, code="EC402", name="Microcontrollers & Embedded Systems", credits=4),
        ]
        db.add_all(subjects)
        await db.flush()

        # 4. Student Profiles, Parent Links, Teacher Assignments, Enrollments
        for idx, stu in enumerate(students):
            sec = sec_a if idx < 30 else sec_b
            db.add(
                StudentProfile(
                    user_id=stu.id,
                    roll_number=f"CSE2024{idx+1:03d}",
                    admission_year=2024,
                    section_id=sec.id,
                )
            )
            # Enroll each CSE student in the first 8 CSE subjects
            for subj in subjects[:8]:
                db.add(Enrollment(student_id=stu.id, subject_id=subj.id, section_id=sec.id))

        for p, s in zip(parents, students[:3]):
            db.add(ParentStudentLink(parent_id=p.id, student_id=s.id, relationship_label="Parent"))

        # Assign teachers across all 8 CSE subjects (Sections A & B) + 2 ECE subjects
        for i, subj in enumerate(subjects[:8]):
            t = teachers[i % len(teachers)]
            db.add(TeacherAssignment(teacher_id=t.id, subject_id=subj.id, section_id=sec_a.id))
            db.add(TeacherAssignment(teacher_id=t.id, subject_id=subj.id, section_id=sec_b.id))
        db.add(TeacherAssignment(teacher_id=teachers[3].id, subject_id=subjects[8].id, section_id=sec_ece_a.id))
        db.add(TeacherAssignment(teacher_id=teachers[4].id, subject_id=subjects[9].id, section_id=sec_ece_a.id))

        # 5. Public Announcements
        db.add_all(
            [
                PublicAnnouncement(
                    title="Spring 2027 Semester Registration Open",
                    summary="Verify section & 10-subject catalog for Academic Year 2026-27.",
                    category="Academic",
                    is_ticker=True,
                ),
                PublicAnnouncement(
                    title="75% Minimum Attendance Policy Reminder",
                    summary="Subject-wise attendance below 75% triggers an automated warning prior to exams.",
                    category="Policy",
                    is_ticker=True,
                ),
                PublicAnnouncement(
                    title="Annual Tech & Innovation Symposium",
                    summary="Project & internship showcase submissions open for all cohorts.",
                    category="Campus",
                    is_ticker=True,
                ),
            ]
        )

        # 6. Attendance Sessions across 4 dates for CS401, CS402, CS403 (Sec A)
        # Make students[1], students[4], students[7], students[10] have <75% attendance so At-Risk lights up!
        low_att_indices = {1, 4, 7, 10, 14}
        for day_offset in range(1, 5):
            for subj_idx in range(3):
                sess = AttendanceSession(
                    subject_id=subjects[subj_idx].id,
                    section_id=sec_a.id,
                    teacher_id=teachers[subj_idx].id,
                    session_date=date.today() - timedelta(days=day_offset),
                    slot_label=f"Lecture {5 - day_offset}",
                    topic_covered=f"Unit {subj_idx + 1} Core Concepts (Session {5 - day_offset})",
                )
                db.add(sess)
                await db.flush()
                for stu_idx, stu in enumerate(students[:30]):
                    if stu_idx in low_att_indices and day_offset <= 3:
                        st = "absent"
                    elif stu_idx % 9 == 0 and day_offset == 1:
                        st = "late"
                    else:
                        st = "present"
                    db.add(AttendanceRecord(session_id=sess.id, student_id=stu.id, status=st))

        # 7. Assignments & Sample Submissions
        asg1 = Assignment(
            subject_id=subjects[0].id,
            section_id=sec_a.id,
            teacher_id=teachers[0].id,
            title="Divide & Conquer Problem Set",
            description="Solve 5 recurrence relations and analyze Merge Sort complexity.",
            due_at=datetime.now(timezone.utc) + timedelta(days=5),
            max_marks=20,
            allow_resubmission=True,
        )
        asg2 = Assignment(
            subject_id=subjects[1].id,
            section_id=sec_a.id,
            teacher_id=teachers[1].id,
            title="ER Diagram & 3NF Schema Design",
            description="Design a normalized relational schema for a university library.",
            due_at=datetime.now(timezone.utc) + timedelta(days=7),
            max_marks=25,
            allow_resubmission=True,
        )
        asg3 = Assignment(
            subject_id=subjects[2].id,
            section_id=sec_a.id,
            teacher_id=teachers[2].id,
            title="CPU Scheduling Simulator",
            description="Compare FCFS, SJF, and Round Robin turnaround times.",
            due_at=datetime.now(timezone.utc) - timedelta(days=1),
            max_marks=30,
            allow_resubmission=False,
        )
        db.add_all([asg1, asg2, asg3])
        await db.flush()

        for idx, stu in enumerate(students[:10]):
            db.add(
                AssignmentSubmission(
                    assignment_id=asg1.id,
                    student_id=stu.id,
                    attempt_no=1,
                    file_key=f"submissions/mock_{idx+1}.pdf",
                    file_name=f"solution_roll_{idx+1:03d}.pdf",
                    is_late=False,
                    marks_awarded=18.0 - (idx % 4),
                    feedback="Well-structured proofs.",
                    graded_by=teachers[0].id,
                    graded_at=datetime.now(timezone.utc),
                    status="graded",
                )
            )

        # 8. Exams & Marks (published Mid-Sem)
        mid_exam = Exam(
            semester_id=sem4.id,
            name="Mid-Semester Assessment 2026-27",
            exam_type="internal",
            start_date=date.today() - timedelta(days=14),
            end_date=date.today() - timedelta(days=10),
            is_published=True,
        )
        db.add(mid_exam)
        await db.flush()

        for stu_idx, stu in enumerate(students[:30]):
            for subj_idx in range(4):
                internal = 10.0 if stu_idx in low_att_indices else float(24 + ((stu_idx + subj_idx) % 6))
                external = 22.0 if stu_idx in low_att_indices else float(52 + ((stu_idx * 3 + subj_idx) % 17))
                total = internal + external
                letter, pts = compute_grade(total, 100.0)
                db.add(
                    ExamMark(
                        exam_id=mid_exam.id,
                        subject_id=subjects[subj_idx].id,
                        student_id=stu.id,
                        internal_marks=internal,
                        external_marks=external,
                        total_marks=total,
                        grade_letter=letter,
                        grade_points=pts,
                        entered_by=teachers[subj_idx].id,
                    )
                )

        # 9. Study Materials, Timetable, Substitutions, Notices, Notifications
        db.add_all(
            [
                StudyMaterial(
                    subject_id=subjects[0].id,
                    teacher_id=teachers[0].id,
                    unit_number=1,
                    unit_title="Asymptotic Analysis & Recurrences",
                    title="Unit 1 Lecture Notes & Master Theorem",
                    description="Complete slides and solved recurrence examples.",
                    material_type="video_link",
                    external_url="https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/",
                ),
                StudyMaterial(
                    subject_id=subjects[1].id,
                    teacher_id=teachers[1].id,
                    unit_number=2,
                    unit_title="Relational Algebra & Normalization",
                    title="BCNF & 3NF Decomposition Guide",
                    description="Step-by-step normalization checklist.",
                    material_type="video_link",
                    external_url="https://www.postgresql.org/docs/current/",
                ),
                StudyMaterial(
                    subject_id=subjects[2].id,
                    teacher_id=teachers[2].id,
                    unit_number=1,
                    unit_title="Processes & Threads",
                    title="POSIX Threads & Context Switching Notes",
                    material_type="video_link",
                    external_url="https://pages.cs.wisc.edu/~remzi/OSTEP/",
                ),
            ]
        )

        slot1 = TimetableSlot(section_id=sec_a.id, subject_id=subjects[0].id, teacher_id=teachers[0].id, day_of_week=0, start_time=time(9, 0), end_time=time(10, 0), room="CS-201")
        slot2 = TimetableSlot(section_id=sec_a.id, subject_id=subjects[1].id, teacher_id=teachers[1].id, day_of_week=1, start_time=time(10, 15), end_time=time(11, 15), room="CS-204")
        slot3 = TimetableSlot(section_id=sec_a.id, subject_id=subjects[2].id, teacher_id=teachers[2].id, day_of_week=2, start_time=time(11, 30), end_time=time(12, 30), room="CS-102")
        slot4 = TimetableSlot(section_id=sec_a.id, subject_id=subjects[3].id, teacher_id=teachers[3].id, day_of_week=3, start_time=time(14, 0), end_time=time(15, 0), room="CS-305")
        slot5 = TimetableSlot(section_id=sec_a.id, subject_id=subjects[4].id, teacher_id=teachers[4].id, day_of_week=4, start_time=time(9, 0), end_time=time(10, 0), room="CS-201")
        db.add_all([slot1, slot2, slot3, slot4, slot5])
        await db.flush()

        db.add(
            TimetableSubstitution(
                slot_id=slot2.id,
                sub_date=date.today() + timedelta(days=2),
                substitute_teacher_id=teachers[0].id,
                reason="Faculty attending IEEE conference",
                status="scheduled",
            )
        )

        db.add_all(
            [
                Notice(
                    author_id=admin.id,
                    title="Mid-Semester Marksheets Published",
                    body="Students and parents can view and print the Mid-Semester Assessment 2026-27 marksheet from Exams.",
                    audience_role="all",
                    is_pinned=True,
                ),
                Notice(
                    author_id=teachers[0].id,
                    title="CS401 Extra Doubt-Clearing Session",
                    body="Join Room CS-201 on Friday at 3:30 PM for Master Theorem practice.",
                    audience_role="student",
                    is_pinned=False,
                ),
            ]
        )

        for stu in students[:15]:
            db.add(
                Notification(
                    user_id=stu.id,
                    type="notice",
                    title="Mid-Semester Marksheets Published",
                    body="Your Mid-Semester Assessment 2026-27 results are now live.",
                    link_url="/exams",
                )
            )

        # 10. Quizzes, Doubts, Messaging, Leaves, Calendar, Fees, Feedback, Syllabus, Projects
        q1 = QuestionBank(
            subject_id=subjects[0].id,
            teacher_id=teachers[0].id,
            unit_number=1,
            question_text="What is the worst-case time complexity of Merge Sort?",
            options=["O(n)", "O(n log n)", "O(n^2)", "O(log n)"],
            correct_option_index=1,
            marks=2,
        )
        q2 = QuestionBank(
            subject_id=subjects[0].id,
            teacher_id=teachers[0].id,
            unit_number=1,
            question_text="Which data structure is typically used for BFS traversal?",
            options=["Stack", "Queue", "Priority Queue", "Hash Set"],
            correct_option_index=1,
            marks=2,
        )
        q3 = QuestionBank(
            subject_id=subjects[1].id,
            teacher_id=teachers[1].id,
            unit_number=2,
            question_text="Which normal form eliminates transitive functional dependencies?",
            options=["1NF", "2NF", "3NF", "UNF"],
            correct_option_index=2,
            marks=2,
        )
        db.add_all([q1, q2, q3])
        await db.flush()

        qz1 = Quiz(subject_id=subjects[0].id, section_id=sec_a.id, teacher_id=teachers[0].id, title="Unit 1 Algorithms Quick Check", duration_minutes=10, is_published=True)
        qz2 = Quiz(subject_id=subjects[1].id, section_id=sec_a.id, teacher_id=teachers[1].id, title="DBMS Normalization Quiz", duration_minutes=10, is_published=True)
        db.add_all([qz1, qz2])
        await db.flush()

        db.add_all(
            [
                QuizQuestion(quiz_id=qz1.id, question_id=q1.id, order_index=0),
                QuizQuestion(quiz_id=qz1.id, question_id=q2.id, order_index=1),
                QuizQuestion(quiz_id=qz2.id, question_id=q3.id, order_index=0),
                QuizAttempt(quiz_id=qz1.id, student_id=students[0].id, submitted_at=datetime.now(timezone.utc), answers={}, score=4.0, max_score=4.0, status="submitted"),
            ]
        )

        th1 = DoubtThread(
            subject_id=subjects[0].id,
            author_id=students[0].id,
            title="Master Theorem Case 2 clarification",
            body="When f(n) = Theta(n^(log_b a) log^k n), how does k affect the final bound?",
        )
        db.add(th1)
        await db.flush()
        db.add(
            DoubtReply(
                thread_id=th1.id,
                author_id=teachers[0].id,
                body="Great question! The bound becomes Theta(n^(log_b a) log^(k+1) n) for k >= 0.",
                is_teacher_reply=True,
            )
        )

        a, b = sorted([students[0].id, teachers[0].id], key=str)
        conv = Conversation(participant_a=a, participant_b=b)
        db.add(conv)
        await db.flush()
        db.add(Message(conversation_id=conv.id, sender_id=students[0].id, body="Hello Professor, could you share the reference paper for Unit 2?"))
        db.add(Message(conversation_id=conv.id, sender_id=teachers[0].id, body="Sure Ananya, I have uploaded it under Study Materials -> Unit 2!"))

        db.add_all(
            [
                LeaveApplication(
                    student_id=students[1].id,
                    from_date=date.today() - timedelta(days=2),
                    to_date=date.today() - timedelta(days=1),
                    reason="Viral fever with medical certificate attached.",
                    status="pending",
                ),
                LeaveApplication(
                    student_id=students[0].id,
                    from_date=date.today() - timedelta(days=10),
                    to_date=date.today() - timedelta(days=10),
                    reason="Representing college at National Hackathon.",
                    status="approved",
                    reviewed_by=admin.id,
                    review_note="Approved under OD quota.",
                ),
                AcademicEvent(
                    semester_id=sem4.id,
                    title="Annual Tech & Innovation Symposium",
                    event_type="event",
                    start_date=date.today() + timedelta(days=12),
                    end_date=date.today() + timedelta(days=13),
                    description="Student project and internship showcase.",
                ),
                AcademicEvent(
                    semester_id=sem4.id,
                    title="End-Semester Theory Examinations",
                    event_type="exam",
                    start_date=date.today() + timedelta(days=30),
                    end_date=date.today() + timedelta(days=42),
                    description="Final theory exams for Semester 4.",
                ),
            ]
        )

        for idx, stu in enumerate(students[:20]):
            is_paid = idx % 3 != 0
            db.add(
                FeeRecord(
                    student_id=stu.id,
                    semester_id=sem4.id,
                    fee_head="Semester 4 Tuition & Lab Fee",
                    amount_due=65000.0,
                    amount_paid=65000.0 if is_paid else 30000.0,
                    due_date=date.today() - timedelta(days=10),
                    status="paid" if is_paid else "partial",
                    receipt_number=f"GL-REC-2026{idx+1:03d}" if is_paid else None,
                    paid_at=datetime.now(timezone.utc) - timedelta(days=15) if is_paid else None,
                )
            )

        fb_form = FeedbackForm(
            semester_id=sem4.id,
            title="Mid-Semester Course Feedback",
            questions=[
                {"key": "clarity", "label": "Clarity of lectures (1-5)"},
                {"key": "pacing", "label": "Course pacing (1-5)"},
            ],
            is_active=True,
        )
        db.add(fb_form)
        await db.flush()
        for idx in range(5):
            digest = hashlib.sha256(f"{fb_form.id}:{subjects[0].id}:{students[idx].id}".encode()).hexdigest()
            db.add(
                FeedbackResponse(
                    form_id=fb_form.id,
                    subject_id=subjects[0].id,
                    answers={"clarity": 5, "pacing": 4},
                    submission_hash=digest,
                )
            )

        db.add_all(
            [
                SyllabusUnit(subject_id=subjects[0].id, unit_number=1, title="Asymptotic Analysis & Recurrences", planned_hours=10, completed_hours=10, status="completed"),
                SyllabusUnit(subject_id=subjects[0].id, unit_number=2, title="Divide & Conquer + Greedy", planned_hours=12, completed_hours=7, status="in_progress"),
                SyllabusUnit(subject_id=subjects[1].id, unit_number=1, title="ER Modeling & Relational Algebra", planned_hours=10, completed_hours=10, status="completed"),
                SyllabusUnit(subject_id=subjects[1].id, unit_number=2, title="SQL & Query Optimization", planned_hours=12, completed_hours=5, status="in_progress"),
                ProjectInternship(student_id=students[0].id, mentor_id=teachers[0].id, entry_type="internship", title="Full-Stack Campus Analytics Intern", organization="Gyanloop Labs", start_date=date.today() - timedelta(days=20), status="in_progress"),
                ProjectInternship(student_id=students[1].id, mentor_id=teachers[1].id, entry_type="project", title="Distributed Key-Value Store", organization="CSE Systems Lab", start_date=date.today() - timedelta(days=15), status="in_progress"),
            ]
        )

        await db.commit()
        print("Rich mock data seeded: 10 subjects, 55 students, 5 teachers, and all 20 modules populated.")


if __name__ == "__main__":
    asyncio.run(seed())
