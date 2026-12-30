from datetime import date
from decimal import Decimal
from secrets import token_urlsafe

from sqlalchemy import select

from app.database.session import SessionLocal
from app.models.auth import Role, User
from app.models.academic import (
    Department,
    Programme,
    AcademicTerm,
    Student,
    Faculty,
    Course,
    CourseEnrollment,
    FacultyAssignment,
)
from app.models.examination import ExaminationRoom
from app.security.password import hash_password


def get_or_create(db, model, lookup, defaults=None):
    record = db.scalar(
        select(model).filter_by(**lookup)
    )

    if record is not None:
        return record

    record = model(
        **lookup,
        **(defaults or {}),
    )

    db.add(record)
    db.flush()

    print(f"[CREATED] {model.__name__}: {record.id}")

    return record


def get_or_create_user(db, name, email, role_code):
    role = db.scalar(
        select(Role).where(Role.code == role_code)
    )

    if role is None:
        raise RuntimeError(
            f"Required role missing: {role_code}"
        )

    user = db.scalar(
        select(User).where(User.email == email)
    )

    if user is not None:
        if user.role_id != role.id:
            raise ValueError(
                f"Unexpected role for {email}"
            )

        return user

    user = User(
        full_name=name,
        email=email,
        password_hash=hash_password(token_urlsafe(24)),
        role_id=role.id,
        is_active=True,
    )

    db.add(user)
    db.flush()

    print(f"[CREATED] User: {user.id} ({role_code})")

    return user


def seed_academic_data():

    with SessionLocal() as db:

        try:

            department = get_or_create(
                db,
                Department,
                {"code": "CE"},
                {
                    "name": "Computer Engineering",
                    "is_active": True,
                },
            )

            programme = get_or_create(
                db,
                Programme,
                {"code": "MTECH-CE"},
                {
                    "department_id": department.id,
                    "name": "M.Tech Computer Engineering",
                    "duration_semesters": 4,
                    "is_active": True,
                },
            )

            term = get_or_create(
                db,
                AcademicTerm,
                {
                    "academic_year": "2026-2027",
                    "term_number": 1,
                },
                {
                    "start_date": date(2026, 8, 1),
                    "end_date": date(2027, 1, 31),
                    "is_active": True,
                },
            )

            course_data = [
                (
                    "COCE5011T",
                    "Advanced Algorithms",
                    "4.00",
                ),
                (
                    "COCE5012S",
                    "Cloud Computing",
                    "3.00",
                ),
                (
                    "SE101",
                    "Software Engineering",
                    "3.00",
                ),
                (
                    "CND101",
                    "Computer Networks and Design",
                    "3.00",
                ),
            ]

            courses = []

            for code, name, credits in course_data:

                course = get_or_create(
                    db,
                    Course,
                    {"code": code},
                    {
                        "programme_id": programme.id,
                        "name": name,
                        "credits": Decimal(credits),
                        "semester_number": 1,
                        "course_type": "THEORY",
                        "is_active": True,
                    },
                )

                courses.append(course)

            student_data = [
                ("Demo Student", "student@example.com"),
                ("Student Two", "student2@example.com"),
                ("Student Three", "student3@example.com"),
                ("Student Four", "student4@example.com"),
                ("Student Five", "student5@example.com"),
            ]

            students = []

            for index, (name, email) in enumerate(
                student_data,
                start=1,
            ):

                user = get_or_create_user(
                    db,
                    name,
                    email,
                    "STUDENT",
                )

                student = get_or_create(
                    db,
                    Student,
                    {"user_id": user.id},
                    {
                        "programme_id": programme.id,
                        "registration_number": (
                            f"MTECH2026{index:03d}"
                        ),
                        "roll_number": f"{index:02d}",
                        "admission_year": 2026,
                        "current_semester": 1,
                        "is_active": True,
                    },
                )

                students.append(student)

            faculty_data = [
                ("Demo Faculty", "faculty@example.com"),
                ("Faculty Two", "faculty2@example.com"),
                ("Faculty Three", "faculty3@example.com"),
                ("Faculty Four", "faculty4@example.com"),
            ]

            faculty_members = []

            for index, (name, email) in enumerate(
                faculty_data,
                start=1,
            ):

                user = get_or_create_user(
                    db,
                    name,
                    email,
                    "FACULTY",
                )

                faculty = get_or_create(
                    db,
                    Faculty,
                    {"user_id": user.id},
                    {
                        "department_id": department.id,
                        "employee_code": f"FAC{index:03d}",
                        "designation": "Assistant Professor",
                        "is_active": True,
                    },
                )

                faculty_members.append(faculty)

            for student in students:
                for course in courses:

                    get_or_create(
                        db,
                        CourseEnrollment,
                        {
                            "student_id": student.id,
                            "course_id": course.id,
                            "academic_term_id": term.id,
                        },
                        {"status": "ENROLLED"},
                    )

            for faculty, course in zip(
                faculty_members,
                courses,
            ):

                get_or_create(
                    db,
                    FacultyAssignment,
                    {
                        "faculty_id": faculty.id,
                        "course_id": course.id,
                        "academic_term_id": term.id,
                    },
                    {"is_active": True},
                )

            rooms = [
                ("R101", "Main Building", 40),
                ("R102", "Main Building", 60),
                ("R103", "Academic Building", 30),
            ]

            for code, building, capacity in rooms:

                get_or_create(
                    db,
                    ExaminationRoom,
                    {"room_code": code},
                    {
                        "building": building,
                        "capacity": capacity,
                        "is_active": True,
                    },
                )

            db.commit()

            print("\n" + "=" * 60)
            print("ACADEMIC DATA INITIALIZATION PASSED")
            print("=" * 60)
            print("Department ID:", department.id)
            print("Programme ID:", programme.id)
            print("Academic term ID:", term.id)
            print("Courses:", len(courses))
            print("Students:", len(students))
            print("Faculty members:", len(faculty_members))
            print("Course enrollments:", len(students) * len(courses))
            print("Faculty assignments:", len(faculty_members))
            print("Examination rooms:", len(rooms))

        except Exception:
            db.rollback()
            raise


if __name__ == "__main__":
    seed_academic_data()