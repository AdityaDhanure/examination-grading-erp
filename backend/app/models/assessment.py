from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base
from app.models.mixins import TimestampMixin


class AssessmentComponent(TimestampMixin, Base):

    __tablename__ = "assessment_components"

    __table_args__ = (
        UniqueConstraint(
            "examination_id",
            "course_id",
            "code",
            name="uq_exam_course_component",
        ),
        CheckConstraint(
            "maximum_marks > 0",
            name="positive_maximum_marks",
        ),
        CheckConstraint(
            "passing_marks >= 0 "
            "AND passing_marks <= maximum_marks",
            name="valid_passing_marks",
        ),
        CheckConstraint(
            "weightage > 0 AND weightage <= 100",
            name="valid_weightage",
        ),
        CheckConstraint(
            "component_type IN "
            "('INTERNAL', 'EXTERNAL', 'PRACTICAL', "
            "'PROJECT', 'VIVA')",
            name="valid_component_type",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True
    )

    examination_id: Mapped[int] = mapped_column(
        ForeignKey("examinations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    course_id: Mapped[int] = mapped_column(
        ForeignKey("courses.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    code: Mapped[str] = mapped_column(
        String(30), nullable=False
    )

    name: Mapped[str] = mapped_column(
        String(100), nullable=False
    )

    component_type: Mapped[str] = mapped_column(
        String(20), nullable=False
    )

    maximum_marks: Mapped[Decimal] = mapped_column(
        Numeric(7, 2), nullable=False
    )

    passing_marks: Mapped[Decimal] = mapped_column(
        Numeric(7, 2), nullable=False
    )

    weightage: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), nullable=False
    )


class MarksSubmission(TimestampMixin, Base):

    __tablename__ = "marks_submissions"

    __table_args__ = (
        UniqueConstraint(
            "component_id",
            name="uq_component_submission",
        ),
        CheckConstraint(
            "status IN "
            "('DRAFT', 'SUBMITTED', 'APPROVED', 'RETURNED')",
            name="valid_status",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True
    )

    component_id: Mapped[int] = mapped_column(
        ForeignKey(
            "assessment_components.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
    )

    faculty_id: Mapped[int] = mapped_column(
        ForeignKey("faculty.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="DRAFT",
        server_default="DRAFT",
        nullable=False,
    )

    submitted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    reviewed_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=True,
    )

    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    review_remarks: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )


class StudentMark(TimestampMixin, Base):

    __tablename__ = "student_marks"

    __table_args__ = (
        UniqueConstraint(
            "component_id",
            "student_id",
            name="uq_student_component_mark",
        ),
        CheckConstraint(
            "status IN ('PENDING', 'PRESENT', 'ABSENT')",
            name="valid_status",
        ),
        CheckConstraint(
            "(status = 'PRESENT' AND marks_obtained IS NOT NULL "
            "AND marks_obtained >= 0) OR "
            "(status IN ('PENDING', 'ABSENT') "
            "AND marks_obtained IS NULL)",
            name="valid_mark_status",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True
    )

    component_id: Mapped[int] = mapped_column(
        ForeignKey(
            "assessment_components.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    student_id: Mapped[int] = mapped_column(
        ForeignKey("students.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    marks_obtained: Mapped[Decimal | None] = mapped_column(
        Numeric(7, 2), nullable=True
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="PENDING",
        server_default="PENDING",
        nullable=False,
    )

    entered_by: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )

    remarks: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )