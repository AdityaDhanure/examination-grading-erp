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
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base
from app.models.mixins import TimestampMixin


class EligibilityRule(TimestampMixin, Base):

    __tablename__ = "eligibility_rules"

    __table_args__ = (
        UniqueConstraint(
            "examination_id",
            "programme_id",
            name="uq_eligibility_exam_programme",
        ),
        CheckConstraint(
            "minimum_attendance BETWEEN 0 AND 100",
            name="valid_attendance_threshold",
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

    programme_id: Mapped[int] = mapped_column(
        ForeignKey("programmes.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    minimum_attendance: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), nullable=False
    )

    require_fee_clearance: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default=text("false"),
        nullable=False,
    )

    require_registration: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default=text("true"),
        nullable=False,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default=text("true"),
        nullable=False,
    )


class StudentEligibility(TimestampMixin, Base):

    __tablename__ = "student_eligibility"

    __table_args__ = (
        UniqueConstraint(
            "student_id",
            "schedule_id",
            name="uq_student_schedule_eligibility",
        ),
        CheckConstraint(
            "attendance_percentage BETWEEN 0 AND 100",
            name="valid_attendance_percentage",
        ),
        CheckConstraint(
            "status IN "
            "('PENDING', 'ELIGIBLE', 'INELIGIBLE')",
            name="valid_status",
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

    schedule_id: Mapped[int] = mapped_column(
        ForeignKey(
            "examination_schedules.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    rule_id: Mapped[int] = mapped_column(
        ForeignKey("eligibility_rules.id", ondelete="RESTRICT"),
        nullable=False,
    )

    attendance_percentage: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 2), nullable=True
    )

    fee_cleared: Mapped[bool | None] = mapped_column(
        Boolean, nullable=True
    )

    registration_completed: Mapped[bool | None] = mapped_column(
        Boolean, nullable=True
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="PENDING",
        server_default="PENDING",
        nullable=False,
    )

    reason: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )

    evaluated_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=True,
    )

    evaluated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class HallTicket(TimestampMixin, Base):

    __tablename__ = "hall_tickets"

    __table_args__ = (
        UniqueConstraint(
            "student_id",
            "examination_id",
            name="uq_student_examination_ticket",
        ),
        CheckConstraint(
            "status IN ('ISSUED', 'REVOKED')",
            name="valid_status",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True
    )

    ticket_number: Mapped[str] = mapped_column(
        String(50), unique=True, nullable=False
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

    issued_by: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )

    issued_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="ISSUED",
        server_default="ISSUED",
        nullable=False,
    )


class HallTicketItem(Base):

    __tablename__ = "hall_ticket_items"

    __table_args__ = (
        UniqueConstraint(
            "hall_ticket_id",
            "schedule_id",
            name="uq_ticket_schedule",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True
    )

    hall_ticket_id: Mapped[int] = mapped_column(
        ForeignKey("hall_tickets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    schedule_id: Mapped[int] = mapped_column(
        ForeignKey(
            "examination_schedules.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    eligibility_id: Mapped[int] = mapped_column(
        ForeignKey(
            "student_eligibility.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
    )