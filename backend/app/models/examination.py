from datetime import date, time

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    ForeignKey,
    Integer,
    String,
    Time,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base
from app.models.mixins import TimestampMixin


class Examination(TimestampMixin, Base):

    __tablename__ = "examinations"

    __table_args__ = (
        UniqueConstraint(
            "academic_term_id",
            "code",
            name="uq_examination_term_code",
        ),
        CheckConstraint(
            "exam_type IN "
            "('MID_SEMESTER', 'END_SEMESTER', 'SUPPLEMENTARY')",
            name="valid_exam_type",
        ),
        CheckConstraint(
            "end_date >= start_date",
            name="valid_date_range",
        ),
        CheckConstraint(
            "status IN "
            "('DRAFT', 'SCHEDULED', 'PUBLISHED', "
            "'COMPLETED', 'CANCELLED')",
            name="valid_status",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True
    )

    academic_term_id: Mapped[int] = mapped_column(
        ForeignKey("academic_terms.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    code: Mapped[str] = mapped_column(
        String(30), nullable=False
    )

    name: Mapped[str] = mapped_column(
        String(150), nullable=False
    )

    exam_type: Mapped[str] = mapped_column(
        String(30), nullable=False
    )

    start_date: Mapped[date] = mapped_column(
        Date, nullable=False
    )

    end_date: Mapped[date] = mapped_column(
        Date, nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="DRAFT",
        server_default="DRAFT",
        nullable=False,
    )

    created_by: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )


class ExaminationRoom(TimestampMixin, Base):

    __tablename__ = "examination_rooms"

    __table_args__ = (
        CheckConstraint(
            "capacity > 0",
            name="positive_capacity",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True
    )

    room_code: Mapped[str] = mapped_column(
        String(30), unique=True, nullable=False
    )

    building: Mapped[str] = mapped_column(
        String(100), nullable=False
    )

    capacity: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default=text("true"),
        nullable=False,
    )


class ExaminationSchedule(TimestampMixin, Base):

    __tablename__ = "examination_schedules"

    __table_args__ = (
        UniqueConstraint(
            "examination_id",
            "course_id",
            name="uq_examination_course_schedule",
        ),
        CheckConstraint(
            "end_time > start_time",
            name="valid_time_range",
        ),
        CheckConstraint(
            "status IN "
            "('SCHEDULED', 'COMPLETED', 'CANCELLED')",
            name="valid_status",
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

    room_id: Mapped[int] = mapped_column(
        ForeignKey("examination_rooms.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    exam_date: Mapped[date] = mapped_column(
        Date, nullable=False
    )

    start_time: Mapped[time] = mapped_column(
        Time, nullable=False
    )

    end_time: Mapped[time] = mapped_column(
        Time, nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="SCHEDULED",
        server_default="SCHEDULED",
        nullable=False,
    )