from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.models.auth import User, AuditLog
from app.models.academic import (
    Student,
    Programme,
    Course,
    CourseEnrollment,
)
from app.models.examination import (
    Examination,
    ExaminationSchedule,
    ExaminationRoom,
)
from app.models.eligibility import (
    EligibilityRule,
    StudentEligibility,
    HallTicket,
    HallTicketItem,
)


class EligibilityRepository:

    def __init__(self, db: Session):
        self.db = db

    def lock(self):
        self.db.execute(
            text("SELECT pg_advisory_xact_lock(73002)")
        )

    def get(self, model, record_id):
        return self.db.get(model, record_id)

    def add(self, record):
        self.db.add(record)
        self.db.flush()
        return record

    def find_rule(self, examination_id, programme_id):
        return self.db.scalar(
            select(EligibilityRule).where(
                EligibilityRule.examination_id
                == examination_id,
                EligibilityRule.programme_id
                == programme_id,
            )
        )

    def list_rules(self, examination_id=None):
        query = select(EligibilityRule)

        if examination_id is not None:
            query = query.where(
                EligibilityRule.examination_id
                == examination_id
            )

        return self.db.scalars(
            query.order_by(EligibilityRule.id)
        ).all()

    def find_eligibility(self, student_id, schedule_id):
        return self.db.scalar(
            select(StudentEligibility).where(
                StudentEligibility.student_id == student_id,
                StudentEligibility.schedule_id == schedule_id,
            )
        )

    def is_enrolled(self, student_id, course_id, term_id):
        return self.db.scalar(
            select(CourseEnrollment.id).where(
                CourseEnrollment.student_id == student_id,
                CourseEnrollment.course_id == course_id,
                CourseEnrollment.academic_term_id == term_id,
                CourseEnrollment.status == "ENROLLED",
            )
        ) is not None

    def list_eligibility(
        self,
        examination_id=None,
        student_id=None,
    ):
        query = (
            select(StudentEligibility)
            .join(
                ExaminationSchedule,
                ExaminationSchedule.id
                == StudentEligibility.schedule_id,
            )
        )

        if examination_id is not None:
            query = query.where(
                ExaminationSchedule.examination_id
                == examination_id
            )

        if student_id is not None:
            query = query.where(
                StudentEligibility.student_id == student_id
            )

        return self.db.scalars(
            query.order_by(StudentEligibility.id)
        ).all()

    def find_ticket(self, student_id, examination_id):
        return self.db.scalar(
            select(HallTicket).where(
                HallTicket.student_id == student_id,
                HallTicket.examination_id == examination_id,
            )
        )

    def list_tickets(
        self,
        examination_id=None,
        student_id=None,
    ):
        query = select(HallTicket)

        if examination_id is not None:
            query = query.where(
                HallTicket.examination_id == examination_id
            )

        if student_id is not None:
            query = query.where(
                HallTicket.student_id == student_id
            )

        return self.db.scalars(
            query.order_by(HallTicket.id)
        ).all()

    def student_for_user(self, user_id):
        return self.db.scalar(
            select(Student).where(
                Student.user_id == user_id,
                Student.is_active.is_(True),
            )
        )

    def ticket_items(self, ticket_id):
        query = (
            select(
                ExaminationSchedule,
                Course,
                ExaminationRoom,
            )
            .select_from(HallTicketItem)
            .join(
                ExaminationSchedule,
                ExaminationSchedule.id
                == HallTicketItem.schedule_id,
            )
            .join(
                Course,
                Course.id == ExaminationSchedule.course_id,
            )
            .join(
                ExaminationRoom,
                ExaminationRoom.id
                == ExaminationSchedule.room_id,
            )
            .where(
                HallTicketItem.hall_ticket_id == ticket_id
            )
            .order_by(
                ExaminationSchedule.exam_date,
                ExaminationSchedule.start_time,
            )
        )

        return self.db.execute(query).all()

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