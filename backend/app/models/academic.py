from datetime import date
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base
from app.models.mixins import TimestampMixin


class Department(TimestampMixin, Base):

    __tablename__ = "departments"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    code: Mapped[str] = mapped_column(
        String(20),
        unique=True,
        nullable=False,
    )

    name: Mapped[str] = mapped_column(
        String(150),
        unique=True,
        nullable=False,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default=text("true"),
        nullable=False,
    )


class Programme(TimestampMixin, Base):

    __tablename__ = "programmes"

    __table_args__ = (
        CheckConstraint(
            "duration_semesters > 0",
            name="positive_duration",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    department_id: Mapped[int] = mapped_column(
        ForeignKey(
            "departments.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    code: Mapped[str] = mapped_column(
        String(30),
        unique=True,
        nullable=False,
    )

    name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    duration_semesters: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default=text("true"),
        nullable=False,
    )


class AcademicTerm(TimestampMixin, Base):

    __tablename__ = "academic_terms"

    __table_args__ = (
        UniqueConstraint(
            "academic_year",
            "term_number",
            name="uq_academic_term_year_number",
        ),
        CheckConstraint(
            "term_number IN (1, 2)",
            name="valid_term_number",
        ),
        CheckConstraint(
            "end_date >= start_date",
            name="valid_date_range",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    academic_year: Mapped[str] = mapped_column(
        String(9),
        nullable=False,
    )

    term_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    start_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )

    end_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default=text("true"),
        nullable=False,
    )


class Student(TimestampMixin, Base):

    __tablename__ = "students"

    __table_args__ = (
        CheckConstraint(
            "current_semester > 0",
            name="positive_semester",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        unique=True,
        nullable=False,
    )

    programme_id: Mapped[int] = mapped_column(
        ForeignKey(
            "programmes.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    registration_number: Mapped[str] = mapped_column(
        String(30),
        unique=True,
        nullable=False,
    )

    roll_number: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    admission_year: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    current_semester: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default=text("true"),
        nullable=False,
    )


class Faculty(TimestampMixin, Base):

    __tablename__ = "faculty"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        unique=True,
        nullable=False,
    )

    department_id: Mapped[int] = mapped_column(
        ForeignKey(
            "departments.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    employee_code: Mapped[str] = mapped_column(
        String(30),
        unique=True,
        nullable=False,
    )

    designation: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default=text("true"),
        nullable=False,
    )


class Course(TimestampMixin, Base):

    __tablename__ = "courses"

    __table_args__ = (
        CheckConstraint(
            "credits > 0",
            name="positive_credits",
        ),
        CheckConstraint(
            "semester_number > 0",
            name="positive_semester",
        ),
        CheckConstraint(
            "course_type IN ('THEORY', 'PRACTICAL', 'PROJECT')",
            name="valid_course_type",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    programme_id: Mapped[int] = mapped_column(
        ForeignKey(
            "programmes.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    code: Mapped[str] = mapped_column(
        String(30),
        unique=True,
        nullable=False,
    )

    name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    credits: Mapped[Decimal] = mapped_column(
        Numeric(5, 2),
        nullable=False,
    )

    semester_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    course_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default=text("true"),
        nullable=False,
    )


class CourseEnrollment(TimestampMixin, Base):

    __tablename__ = "course_enrollments"

    __table_args__ = (
        UniqueConstraint(
            "student_id",
            "course_id",
            "academic_term_id",
            name="uq_student_course_term",
        ),
        CheckConstraint(
            "status IN ('ENROLLED', 'COMPLETED', 'WITHDRAWN')",
            name="valid_enrollment_status",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    student_id: Mapped[int] = mapped_column(
        ForeignKey("students.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    course_id: Mapped[int] = mapped_column(
        ForeignKey("courses.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    academic_term_id: Mapped[int] = mapped_column(
        ForeignKey(
            "academic_terms.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="ENROLLED",
        server_default="ENROLLED",
        nullable=False,
    )


class FacultyAssignment(TimestampMixin, Base):

    __tablename__ = "faculty_assignments"

    __table_args__ = (
        UniqueConstraint(
            "faculty_id",
            "course_id",
            "academic_term_id",
            name="uq_faculty_course_term",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    faculty_id: Mapped[int] = mapped_column(
        ForeignKey("faculty.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    course_id: Mapped[int] = mapped_column(
        ForeignKey("courses.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    academic_term_id: Mapped[int] = mapped_column(
        ForeignKey(
            "academic_terms.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default=text("true"),
        nullable=False,
    )