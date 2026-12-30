from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base
from app.models.mixins import TimestampMixin


class GradingScheme(TimestampMixin, Base):

    __tablename__ = "grading_schemes"

    __table_args__ = (
        UniqueConstraint(
            "programme_id",
            "code",
            name="uq_programme_grading_scheme",
        ),
        CheckConstraint(
            "maximum_grade_point > 0",
            name="positive_maximum_grade_point",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True
    )

    programme_id: Mapped[int] = mapped_column(
        ForeignKey("programmes.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    code: Mapped[str] = mapped_column(
        String(30), nullable=False
    )

    name: Mapped[str] = mapped_column(
        String(100), nullable=False
    )

    maximum_grade_point: Mapped[Decimal] = mapped_column(
        Numeric(5, 2),
        default=Decimal("10.00"),
        server_default="10.00",
        nullable=False,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default=text("true"),
        nullable=False,
    )


class GradeBand(TimestampMixin, Base):

    __tablename__ = "grade_bands"

    __table_args__ = (
        UniqueConstraint(
            "grading_scheme_id",
            "letter_grade",
            name="uq_scheme_letter_grade",
        ),
        CheckConstraint(
            "minimum_percentage >= 0 "
            "AND maximum_percentage <= 100 "
            "AND minimum_percentage < maximum_percentage",
            name="valid_percentage_range",
        ),
        CheckConstraint(
            "grade_point >= 0",
            name="nonnegative_grade_point",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True
    )

    grading_scheme_id: Mapped[int] = mapped_column(
        ForeignKey("grading_schemes.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    letter_grade: Mapped[str] = mapped_column(
        String(5), nullable=False
    )

    minimum_percentage: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), nullable=False
    )

    maximum_percentage: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), nullable=False
    )

    grade_point: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), nullable=False
    )

    is_passing: Mapped[bool] = mapped_column(
        Boolean, nullable=False
    )


class StudentResult(TimestampMixin, Base):

    __tablename__ = "student_results"

    __table_args__ = (
        UniqueConstraint(
            "student_id",
            "examination_id",
            name="uq_student_examination_result",
        ),
        CheckConstraint(
            "status IN "
            "('DRAFT', 'UNDER_REVIEW', 'APPROVED', "
            "'RETURNED', 'PUBLISHED')",
            name="valid_status",
        ),
        CheckConstraint(
            "outcome IN ('PENDING', 'PASS', 'FAIL')",
            name="valid_outcome",
        ),
        CheckConstraint(
            "sgpa >= 0",
            name="nonnegative_sgpa",
        ),
        CheckConstraint(
            "total_credits >= 0 "
            "AND earned_credits >= 0 "
            "AND earned_credits <= total_credits",
            name="valid_credits",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True
    )

    student_id: Mapped[int] = mapped_column(
        ForeignKey("students.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    examination_id: Mapped[int] = mapped_column(
        ForeignKey("examinations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    grading_scheme_id: Mapped[int] = mapped_column(
        ForeignKey("grading_schemes.id", ondelete="RESTRICT"),
        nullable=False,
    )

    total_credits: Mapped[Decimal] = mapped_column(
        Numeric(7, 2),
        default=Decimal("0"),
        server_default="0",
        nullable=False,
    )

    earned_credits: Mapped[Decimal] = mapped_column(
        Numeric(7, 2),
        default=Decimal("0"),
        server_default="0",
        nullable=False,
    )

    sgpa: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 2), nullable=True
    )

    outcome: Mapped[str] = mapped_column(
        String(20),
        default="PENDING",
        server_default="PENDING",
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="DRAFT",
        server_default="DRAFT",
        nullable=False,
    )

    calculated_by: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )

    approved_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=True,
    )

    approved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    published_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=True,
    )

    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    remarks: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )


class CourseResult(TimestampMixin, Base):

    __tablename__ = "course_results"

    __table_args__ = (
        UniqueConstraint(
            "student_result_id",
            "course_id",
            name="uq_result_course",
        ),
        CheckConstraint(
            "percentage BETWEEN 0 AND 100",
            name="valid_percentage",
        ),
        CheckConstraint(
            "credits > 0",
            name="positive_credits",
        ),
        CheckConstraint(
            "grade_point >= 0",
            name="nonnegative_grade_point",
        ),
        CheckConstraint(
            "outcome IN ('PASS', 'FAIL', 'ABSENT')",
            name="valid_outcome",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True
    )

    student_result_id: Mapped[int] = mapped_column(
        ForeignKey("student_results.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    course_id: Mapped[int] = mapped_column(
        ForeignKey("courses.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    grade_band_id: Mapped[int | None] = mapped_column(
        ForeignKey("grade_bands.id", ondelete="RESTRICT"),
        nullable=True,
    )

    percentage: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), nullable=False
    )

    letter_grade: Mapped[str] = mapped_column(
        String(5), nullable=False
    )

    grade_point: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), nullable=False
    )

    credits: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), nullable=False
    )

    outcome: Mapped[str] = mapped_column(
        String(20), nullable=False
    )