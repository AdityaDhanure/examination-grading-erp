from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.models.auth import User
from app.models.academic import Student, Programme
from app.models.examination import (
    Examination,
    ExaminationSchedule,
)
from app.models.eligibility import (
    EligibilityRule,
    StudentEligibility,
    HallTicket,
    HallTicketItem,
)
from app.repositories.eligibility import (
    EligibilityRepository,
)
from app.schemas.eligibility import (
    HallTicketDetailResponse,
    HallTicketResponse,
    HallTicketItemResponse,
)


class EligibilityError(Exception):

    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.status_code = status_code


class EligibilityService:

    def __init__(self, db: Session):
        self.db = db
        self.repository = EligibilityRepository(db)

    def get_examination(self, examination_id):
        exam = self.repository.get(
            Examination, examination_id
        )

        if exam is None:
            raise EligibilityError(
                "Examination not found.", 404
            )

        return exam

    def get_student(self, student_id):
        student = self.repository.get(
            Student, student_id
        )

        if student is None:
            raise EligibilityError(
                "Student not found.", 404
            )

        user = self.repository.get(User, student.user_id)

        if (
            not student.is_active
            or user is None
            or not user.is_active
        ):
            raise EligibilityError("Student is inactive.")

        return student

    def require_published(self, examination):
        if examination.status != "PUBLISHED":
            raise EligibilityError(
                "Examination timetable must be published.",
                409,
            )

    def create_rule(self, request, actor):
        self.repository.lock()

        exam = self.get_examination(
            request.examination_id
        )

        if exam.status not in {
            "DRAFT", "SCHEDULED", "PUBLISHED"
        }:
            raise EligibilityError(
                "Examination cannot accept eligibility rules.",
                409,
            )

        programme = self.repository.get(
            Programme, request.programme_id
        )

        if programme is None or not programme.is_active:
            raise EligibilityError(
                "Invalid or inactive programme."
            )

        if self.repository.find_rule(
            exam.id, programme.id
        ):
            raise EligibilityError(
                "Eligibility rule already exists.", 409
            )

        rule = self.repository.add(
            EligibilityRule(**request.model_dump())
        )

        self.repository.audit(
            actor.id,
            "ELIGIBILITY_RULE_CREATED",
            "ELIGIBILITY_RULE",
            rule.id,
        )

        self.db.commit()
        return rule

    def update_rule(self, rule_id, request, actor):
        self.repository.lock()

        rule = self.repository.get(
            EligibilityRule, rule_id
        )

        if rule is None:
            raise EligibilityError(
                "Eligibility rule not found.", 404
            )

        exam = self.get_examination(
            rule.examination_id
        )

        if exam.status not in {
            "DRAFT", "SCHEDULED", "PUBLISHED"
        }:
            raise EligibilityError(
                "Eligibility rule cannot be modified.", 409
            )

        evaluations = self.repository.list_eligibility(
            examination_id=rule.examination_id
        )

        if any(
            item.rule_id == rule.id
            for item in evaluations
        ):
            raise EligibilityError(
                "Rules cannot be modified after evaluation.",
                409,
            )

        for key, value in request.model_dump().items():
            setattr(rule, key, value)

        self.repository.audit(
            actor.id,
            "ELIGIBILITY_RULE_UPDATED",
            "ELIGIBILITY_RULE",
            rule.id,
        )

        self.db.commit()
        return rule

    def evaluate(self, request, actor):
        self.repository.lock()

        student = self.get_student(request.student_id)

        schedule = self.repository.get(
            ExaminationSchedule,
            request.schedule_id,
        )

        if schedule is None:
            raise EligibilityError(
                "Examination schedule not found.", 404
            )

        if schedule.status != "SCHEDULED":
            raise EligibilityError(
                "Examination schedule is not active.", 409
            )

        exam = self.get_examination(
            schedule.examination_id
        )

        self.require_published(exam)

        if not self.repository.is_enrolled(
            student.id,
            schedule.course_id,
            exam.academic_term_id,
        ):
            raise EligibilityError(
                "Student is not enrolled in this course."
            )

        rule = self.repository.find_rule(
            exam.id,
            student.programme_id,
        )

        if rule is None or not rule.is_active:
            raise EligibilityError(
                "Active eligibility rule not found.", 409
            )

        ticket = self.repository.find_ticket(
            student.id, exam.id
        )

        if ticket and ticket.status == "ISSUED":
            raise EligibilityError(
                "Revoke the issued hall ticket "
                "before reevaluating eligibility.",
                409,
            )

        reasons = []

        if request.attendance_percentage is None:
            reasons.append("Attendance information missing.")

        elif (
            request.attendance_percentage
            < rule.minimum_attendance
        ):
            reasons.append(
                "Minimum attendance requirement not satisfied."
            )

        if (
            rule.require_fee_clearance
            and request.fee_cleared is not True
        ):
            reasons.append("Fee clearance required.")

        if (
            rule.require_registration
            and request.registration_completed is not True
        ):
            reasons.append("Registration incomplete.")

        status = "INELIGIBLE" if reasons else "ELIGIBLE"

        record = self.repository.find_eligibility(
            student.id, schedule.id
        )

        if record is None:
            record = StudentEligibility(
                student_id=student.id,
                schedule_id=schedule.id,
                rule_id=rule.id,
            )
            self.db.add(record)

        record.rule_id = rule.id
        record.attendance_percentage = (
            request.attendance_percentage
        )
        record.fee_cleared = request.fee_cleared
        record.registration_completed = (
            request.registration_completed
        )
        record.status = status
        record.reason = (
            " ".join(reasons)
            if reasons
            else "All eligibility requirements satisfied."
        )
        record.evaluated_by = actor.id
        record.evaluated_at = datetime.now(timezone.utc)

        self.db.flush()

        self.repository.audit(
            actor.id,
            "STUDENT_ELIGIBILITY_EVALUATED",
            "STUDENT_ELIGIBILITY",
            record.id,
            {"status": status},
        )

        self.db.commit()
        return record

    def generate_ticket(self, request, actor):
        self.repository.lock()

        student = self.get_student(request.student_id)
        exam = self.get_examination(request.examination_id)

        self.require_published(exam)

        ticket = self.repository.find_ticket(
            student.id, exam.id
        )

        if ticket and ticket.status == "ISSUED":
            raise EligibilityError(
                "Hall ticket already issued.", 409
            )

        records = self.repository.list_eligibility(
            examination_id=exam.id,
            student_id=student.id,
        )

        eligible = []

        for record in records:

            if record.status != "ELIGIBLE":
                continue

            schedule = self.repository.get(
                ExaminationSchedule,
                record.schedule_id,
            )

            rule = self.repository.get(
                EligibilityRule,
                record.rule_id,
            )

            if (
                schedule is not None
                and schedule.status == "SCHEDULED"
                and rule is not None
                and rule.is_active
                and self.repository.is_enrolled(
                    student.id,
                    schedule.course_id,
                    exam.academic_term_id,
                )
            ):
                eligible.append(record)

        if not eligible:
            raise EligibilityError(
                "No eligible examinations available.", 409
            )

        now = datetime.now(timezone.utc)

        if ticket is None:
            ticket = self.repository.add(
                HallTicket(
                    ticket_number=(
                        f"HT-{exam.id}-{student.id}-"
                        f"{uuid4().hex[:10].upper()}"
                    ),
                    student_id=student.id,
                    examination_id=exam.id,
                    issued_by=actor.id,
                    issued_at=now,
                    status="ISSUED",
                )
            )

        else:
            self.db.execute(
                delete(HallTicketItem).where(
                    HallTicketItem.hall_ticket_id
                    == ticket.id
                )
            )

            ticket.ticket_number = (
                f"HT-{exam.id}-{student.id}-"
                f"{uuid4().hex[:10].upper()}"
            )
            ticket.status = "ISSUED"
            ticket.issued_by = actor.id
            ticket.issued_at = now

        for record in eligible:
            self.db.add(
                HallTicketItem(
                    hall_ticket_id=ticket.id,
                    schedule_id=record.schedule_id,
                    eligibility_id=record.id,
                )
            )

        self.repository.audit(
            actor.id,
            "HALL_TICKET_ISSUED",
            "HALL_TICKET",
            ticket.id,
            {"eligible_courses": len(eligible)},
        )

        self.db.commit()

        return self.ticket_details(ticket.id)

    def revoke_ticket(self, ticket_id, actor):
        self.repository.lock()

        ticket = self.repository.get(
            HallTicket, ticket_id
        )

        if ticket is None:
            raise EligibilityError(
                "Hall ticket not found.", 404
            )

        if ticket.status != "ISSUED":
            raise EligibilityError(
                "Hall ticket is already revoked.", 409
            )

        ticket.status = "REVOKED"

        self.repository.audit(
            actor.id,
            "HALL_TICKET_REVOKED",
            "HALL_TICKET",
            ticket.id,
        )

        self.db.commit()
        return ticket

    def ticket_details(self, ticket_id):
        ticket = self.repository.get(
            HallTicket, ticket_id
        )

        if ticket is None:
            raise EligibilityError(
                "Hall ticket not found.", 404
            )

        student = self.repository.get(
            Student, ticket.student_id
        )

        user = self.repository.get(
            User, student.user_id
        )

        exam = self.get_examination(
            ticket.examination_id
        )

        items = [
            HallTicketItemResponse(
                schedule_id=schedule.id,
                course_code=course.code,
                course_name=course.name,
                exam_date=schedule.exam_date,
                start_time=schedule.start_time,
                end_time=schedule.end_time,
                room_code=room.room_code,
                building=room.building,
            )
            for schedule, course, room
            in self.repository.ticket_items(ticket.id)
        ]

        return HallTicketDetailResponse(
            **HallTicketResponse.model_validate(
                ticket
            ).model_dump(),
            student_name=user.full_name,
            registration_number=student.registration_number,
            roll_number=student.roll_number,
            examination_name=exam.name,
            items=items,
        )