from sqlalchemy import select, func, text
from sqlalchemy.orm import Session

from app.models.academic import (
    AcademicTerm,
    Course,
    CourseEnrollment,
    Student,
)
from app.models.examination import (
    Examination,
    ExaminationRoom,
    ExaminationSchedule,
)
from app.models.auth import AuditLog


class ExaminationRepository:

    def __init__(self, db: Session):
        self.db = db

    def lock_scheduling(self):
        # Serialize scheduling operations within PostgreSQL.
        self.db.execute(
            text("SELECT pg_advisory_xact_lock(73001)")
        )

    def get_term(self, term_id):
        return self.db.get(AcademicTerm, term_id)

    def get_course(self, course_id):
        return self.db.get(Course, course_id)

    def get_room(self, room_id):
        return self.db.get(ExaminationRoom, room_id)

    def get_examination(self, examination_id):
        return self.db.get(Examination, examination_id)

    def get_schedule(self, schedule_id):
        return self.db.get(
            ExaminationSchedule,
            schedule_id,
        )

    def find_examination(self, term_id, code):
        return self.db.scalar(
            select(Examination).where(
                Examination.academic_term_id == term_id,
                Examination.code == code,
            )
        )

    def find_room(self, room_code):
        return self.db.scalar(
            select(ExaminationRoom).where(
                ExaminationRoom.room_code == room_code
            )
        )

    def list_examinations(self, term_id=None):
        query = select(Examination)

        if term_id is not None:
            query = query.where(
                Examination.academic_term_id == term_id
            )

        return self.db.scalars(
            query.order_by(
                Examination.start_date.desc(),
                Examination.id,
            )
        ).all()

    def list_rooms(self):
        return self.db.scalars(
            select(ExaminationRoom).order_by(
                ExaminationRoom.room_code
            )
        ).all()

    def list_schedules(self, examination_id):
        return self.db.scalars(
            select(ExaminationSchedule)
            .where(
                ExaminationSchedule.examination_id
                == examination_id
            )
            .order_by(
                ExaminationSchedule.exam_date,
                ExaminationSchedule.start_time,
            )
        ).all()

    def find_course_schedule(
        self,
        examination_id,
        course_id,
    ):
        return self.db.scalar(
            select(ExaminationSchedule).where(
                ExaminationSchedule.examination_id
                == examination_id,
                ExaminationSchedule.course_id == course_id,
            )
        )

    def enrolled_student_ids(self, course_id, term_id):
        return set(
            self.db.scalars(
                select(CourseEnrollment.student_id)
                .join(
                    Student,
                    Student.id
                    == CourseEnrollment.student_id,
                )
                .where(
                    CourseEnrollment.course_id == course_id,
                    CourseEnrollment.academic_term_id
                    == term_id,
                    CourseEnrollment.status == "ENROLLED",
                    Student.is_active.is_(True),
                )
            ).all()
        )

    def overlapping_schedules(
        self,
        exam_date,
        start_time,
        end_time,
        exclude_schedule_id=None,
    ):
        query = (
            select(
                ExaminationSchedule,
                Examination.academic_term_id,
            )
            .join(
                Examination,
                Examination.id
                == ExaminationSchedule.examination_id,
            )
            .where(
                ExaminationSchedule.exam_date == exam_date,
                ExaminationSchedule.start_time < end_time,
                ExaminationSchedule.end_time > start_time,
                ExaminationSchedule.status != "CANCELLED",
                Examination.status != "CANCELLED",
            )
        )

        if exclude_schedule_id is not None:
            query = query.where(
                ExaminationSchedule.id
                != exclude_schedule_id
            )

        return self.db.execute(query).all()

    def add(self, record):
        self.db.add(record)
        self.db.flush()
        return record

    def audit(
        self,
        actor_id,
        action,
        entity_type,
        entity_id,
        details=None,
    ):
        self.db.add(
            AuditLog(
                user_id=actor_id,
                action=action,
                entity_type=entity_type,
                entity_id=entity_id,
                details=details,
            )
        )