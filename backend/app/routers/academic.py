from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.auth import User
from app.models.academic import (
    Department,
    Programme,
    AcademicTerm,
    Course,
    Student,
    Faculty,
    CourseEnrollment,
    FacultyAssignment,
)
from app.schemas.academic import (
    DepartmentResponse,
    ProgrammeResponse,
    AcademicTermResponse,
    CourseResponse,
    StudentResponse,
    FacultyResponse,
    EnrollmentResponse,
    FacultyAssignmentResponse,
)
from app.security.dependencies import CurrentUser


router = APIRouter(
    prefix="/api/v1/academic",
    tags=["Academic Master Data"],
)

DatabaseSession = Annotated[
    Session,
    Depends(get_db),
]


def require_academic_access(
    current_user: CurrentUser,
) -> User:

    if current_user.role.code not in {
        "ADMIN",
        "EXAM_CELL",
    }:
        raise HTTPException(
            status_code=403,
            detail="Academic administration access required.",
        )

    return current_user


AcademicUser = Annotated[
    User,
    Depends(require_academic_access),
]


@router.get(
    "/departments",
    response_model=list[DepartmentResponse],
)
def list_departments(
    current_user: AcademicUser,
    db: DatabaseSession,
):
    return db.scalars(
        select(Department).order_by(Department.code)
    ).all()


@router.get(
    "/programmes",
    response_model=list[ProgrammeResponse],
)
def list_programmes(
    current_user: AcademicUser,
    db: DatabaseSession,
):
    return db.scalars(
        select(Programme).order_by(Programme.code)
    ).all()


@router.get(
    "/terms",
    response_model=list[AcademicTermResponse],
)
def list_terms(
    current_user: AcademicUser,
    db: DatabaseSession,
):
    return db.scalars(
        select(AcademicTerm).order_by(
            AcademicTerm.academic_year.desc(),
            AcademicTerm.term_number,
        )
    ).all()


@router.get(
    "/courses",
    response_model=list[CourseResponse],
)
def list_courses(
    current_user: AcademicUser,
    db: DatabaseSession,
    programme_id: int | None = None,
):
    query = select(Course)

    if programme_id is not None:
        query = query.where(
            Course.programme_id == programme_id
        )

    return db.scalars(
        query.order_by(Course.code)
    ).all()


@router.get(
    "/students",
    response_model=list[StudentResponse],
)
def list_students(
    current_user: AcademicUser,
    db: DatabaseSession,
    programme_id: int | None = None,
):
    query = (
        select(Student, User.full_name)
        .join(User, Student.user_id == User.id)
    )

    if programme_id is not None:
        query = query.where(
            Student.programme_id == programme_id
        )

    records = db.execute(
        query.order_by(Student.roll_number)
    ).all()

    return [
        StudentResponse(
            id=student.id,
            user_id=student.user_id,
            full_name=full_name,
            programme_id=student.programme_id,
            registration_number=student.registration_number,
            roll_number=student.roll_number,
            current_semester=student.current_semester,
            is_active=student.is_active,
        )
        for student, full_name in records
    ]


@router.get(
    "/faculty",
    response_model=list[FacultyResponse],
)
def list_faculty(
    current_user: AcademicUser,
    db: DatabaseSession,
):
    records = db.execute(
        select(Faculty, User.full_name)
        .join(User, Faculty.user_id == User.id)
        .order_by(Faculty.employee_code)
    ).all()

    return [
        FacultyResponse(
            id=faculty.id,
            user_id=faculty.user_id,
            full_name=full_name,
            department_id=faculty.department_id,
            employee_code=faculty.employee_code,
            designation=faculty.designation,
            is_active=faculty.is_active,
        )
        for faculty, full_name in records
    ]


@router.get(
    "/enrollments",
    response_model=list[EnrollmentResponse],
)
def list_enrollments(
    current_user: AcademicUser,
    db: DatabaseSession,
    course_id: int | None = None,
    academic_term_id: int | None = None,
):
    query = select(CourseEnrollment)

    if course_id is not None:
        query = query.where(
            CourseEnrollment.course_id == course_id
        )

    if academic_term_id is not None:
        query = query.where(
            CourseEnrollment.academic_term_id
            == academic_term_id
        )

    return db.scalars(
        query.order_by(CourseEnrollment.id)
    ).all()


@router.get(
    "/faculty-assignments",
    response_model=list[FacultyAssignmentResponse],
)
def list_faculty_assignments(
    current_user: AcademicUser,
    db: DatabaseSession,
):
    return db.scalars(
        select(FacultyAssignment).order_by(
            FacultyAssignment.id
        )
    ).all()