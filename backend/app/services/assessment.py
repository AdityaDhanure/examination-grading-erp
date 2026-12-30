from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.academic import Course
from app.models.examination import (
    Examination,
    ExaminationSchedule,
)
from app.models.assessment import (
    AssessmentComponent,
    MarksSubmission,
    StudentMark,
)
from app.repositories.assessment import (
    AssessmentRepository,
)


class AssessmentError(Exception):

    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.status_code = status_code


class AssessmentService:

    def __init__(self, db: Session):
        self.db = db
        self.repository = AssessmentRepository(db)

    def is_manager(self, actor):
        return actor.role.code in {
            "ADMIN", "EXAM_CELL"
        }

    def get_component(self, component_id):
        component = self.repository.get(
            AssessmentComponent, component_id
        )

        if component is None:
            raise AssessmentError(
                "Assessment component not found.", 404
            )

        return component

    def get_examination(self, examination_id):
        examination = self.repository.get(
            Examination, examination_id
        )

        if examination is None:
            raise AssessmentError(
                "Examination not found.", 404
            )

        return examination

    def require_faculty(self, actor):
        if actor.role.code != "FACULTY":
            raise AssessmentError(
                "Faculty access required.", 403
            )

        faculty = self.repository.faculty_for_user(
            actor.id
        )

        if faculty is None:
            raise AssessmentError(
                "Faculty profile not found.", 404
            )

        return faculty

    def require_manager(self, actor):
        if not self.is_manager(actor):
            raise AssessmentError(
                "Examination administration access required.",
                403,
            )

    def require_assignment(
        self, actor, course_id, term_id
    ):
        faculty = self.require_faculty(actor)

        if not self.repository.is_assigned(
            faculty.id, course_id, term_id
        ):
            raise AssessmentError(
                "Faculty is not assigned to this course.",
                403,
            )

        return faculty

    def require_component_access(self, component, actor):
        examination = self.get_examination(
            component.examination_id
        )

        if not self.is_manager(actor):
            self.require_assignment(
                actor,
                component.course_id,
                examination.academic_term_id,
            )

        return examination

    def require_published(self, examination):
        if examination.status != "PUBLISHED":
            raise AssessmentError(
                "Examination must be published.",
                409,
            )

    def validate_weightage(
        self,
        examination_id,
        course_id,
        weightage,
        exclude_id=None,
    ):
        components = self.repository.list_components(
            examination_id, course_id
        )

        total = sum(
            (
                component.weightage
                for component in components
                if component.id != exclude_id
            ),
            Decimal("0"),
        )

        if total + weightage > Decimal("100"):
            raise AssessmentError(
                "Combined assessment weightage "
                "cannot exceed 100%."
            )

    def create_component(self, request, actor):
        self.repository.lock()

        examination = self.get_examination(
            request.examination_id
        )

        self.require_published(examination)

        course = self.repository.get(
            Course, request.course_id
        )

        if course is None or not course.is_active:
            raise AssessmentError(
                "Invalid or inactive course."
            )

        if not self.is_manager(actor):
            self.require_assignment(
                actor,
                course.id,
                examination.academic_term_id,
            )

        schedule = self.db.scalar(
            select(ExaminationSchedule).where(
                ExaminationSchedule.examination_id
                == examination.id,
                ExaminationSchedule.course_id == course.id,
                ExaminationSchedule.status == "SCHEDULED",
            )
        )

        if schedule is None:
            raise AssessmentError(
                "Course is not scheduled for this examination."
            )

        code = request.code.strip().upper()
        name = request.name.strip()

        if not code or not name:
            raise AssessmentError(
                "Component code and name are required."
            )

        components = self.repository.list_components(
            examination.id, course.id
        )

        if any(item.code == code for item in components):
            raise AssessmentError(
                "Assessment component already exists.", 409
            )

        self.validate_weightage(
            examination.id,
            course.id,
            request.weightage,
        )

        values = request.model_dump()
        values["code"] = code
        values["name"] = name

        component = self.repository.add(
            AssessmentComponent(**values)
        )

        self.repository.audit(
            actor.id,
            "ASSESSMENT_COMPONENT_CREATED",
            "ASSESSMENT_COMPONENT",
            component.id,
        )

        self.db.commit()
        return component

    def list_components(
        self,
        actor,
        examination_id=None,
        course_id=None,
    ):
        components = self.repository.list_components(
            examination_id, course_id
        )

        if self.is_manager(actor):
            return components

        faculty = self.require_faculty(actor)
        allowed = []

        for component in components:
            examination = self.get_examination(
                component.examination_id
            )

            if self.repository.is_assigned(
                faculty.id,
                component.course_id,
                examination.academic_term_id,
            ):
                allowed.append(component)

        return allowed

    def update_component(
        self, component_id, request, actor
    ):
        self.repository.lock()

        component = self.get_component(component_id)

        examination = self.require_component_access(
            component, actor
        )

        self.require_published(examination)

        if self.repository.find_submission(component.id):
            raise AssessmentError(
                "Component configuration is locked "
                "after marks entry begins.",
                409,
            )

        self.validate_weightage(
            component.examination_id,
            component.course_id,
            request.weightage,
            exclude_id=component.id,
        )

        values = request.model_dump()
        values["name"] = values["name"].strip()

        if not values["name"]:
            raise AssessmentError(
                "Component name is required."
            )

        for key, value in values.items():
            setattr(component, key, value)

        self.repository.audit(
            actor.id,
            "ASSESSMENT_COMPONENT_UPDATED",
            "ASSESSMENT_COMPONENT",
            component.id,
        )

        self.db.commit()
        return component

    def enter_marks(self, component_id, request, actor):
        self.repository.lock()

        component = self.get_component(component_id)

        examination = self.get_examination(
            component.examination_id
        )

        self.require_published(examination)

        faculty = self.require_assignment(
            actor,
            component.course_id,
            examination.academic_term_id,
        )

        submission = self.repository.find_submission(
            component.id
        )

        if submission is not None:

            if submission.faculty_id != faculty.id:
                raise AssessmentError(
                    "Another faculty member owns this submission.",
                    403,
                )

            if submission.status not in {
                "DRAFT", "RETURNED"
            }:
                raise AssessmentError(
                    "Submitted or approved marks are locked.",
                    409,
                )

        enrolled = self.repository.enrolled_student_ids(
            component.course_id,
            examination.academic_term_id,
        )

        # Validate the entire request before writing records.
        for item in request.marks:

            if item.student_id not in enrolled:
                raise AssessmentError(
                    f"Student {item.student_id} "
                    "is not enrolled in this course."
                )

            if (
                item.marks_obtained is not None
                and item.marks_obtained
                > component.maximum_marks
            ):
                raise AssessmentError(
                    "Obtained marks exceed maximum marks."
                )

        if submission is None:
            submission = self.repository.add(
                MarksSubmission(
                    component_id=component.id,
                    faculty_id=faculty.id,
                    status="DRAFT",
                )
            )

        if submission.status == "RETURNED":
            submission.status = "DRAFT"
            submission.submitted_at = None
            submission.reviewed_by = None
            submission.reviewed_at = None
            submission.review_remarks = None

        for item in request.marks:

            record = self.repository.find_mark(
                component.id, item.student_id
            )

            if record is None:
                record = StudentMark(
                    component_id=component.id,
                    student_id=item.student_id,
                    entered_by=actor.id,
                )

                self.db.add(record)

            record.marks_obtained = item.marks_obtained
            record.status = item.status
            record.remarks = item.remarks
            record.entered_by = actor.id

        self.repository.audit(
            actor.id,
            "STUDENT_MARKS_SAVED",
            "ASSESSMENT_COMPONENT",
            component.id,
            {"student_count": len(request.marks)},
        )

        self.db.commit()

        return self.repository.list_marks(component.id)

    def validate_completeness(
        self, component, examination
    ):
        enrolled = self.repository.enrolled_student_ids(
            component.course_id,
            examination.academic_term_id,
        )

        marks = self.repository.list_marks(component.id)

        completed = {
            mark.student_id
            for mark in marks
            if mark.status in {"PRESENT", "ABSENT"}
        }

        if not enrolled or completed != enrolled:
            raise AssessmentError(
                "Marks are incomplete or enrollment "
                "records have changed.",
                409,
            )

    def submit_marks(self, component_id, actor):
        self.repository.lock()

        component = self.get_component(component_id)

        examination = self.get_examination(
            component.examination_id
        )

        self.require_published(examination)

        faculty = self.require_assignment(
            actor,
            component.course_id,
            examination.academic_term_id,
        )

        submission = self.repository.find_submission(
            component.id
        )

        if submission is None:
            raise AssessmentError(
                "No marks available for submission.", 409
            )

        if submission.faculty_id != faculty.id:
            raise AssessmentError(
                "Submission belongs to another faculty member.",
                403,
            )

        if submission.status != "DRAFT":
            raise AssessmentError(
                "Only draft marks can be submitted.", 409
            )

        self.validate_completeness(
            component, examination
        )

        submission.status = "SUBMITTED"
        submission.submitted_at = datetime.now(timezone.utc)

        self.repository.audit(
            actor.id,
            "MARKS_SUBMITTED",
            "MARKS_SUBMISSION",
            submission.id,
        )

        self.db.commit()
        return submission

    def review_submission(
        self,
        submission_id,
        request,
        actor,
        approve,
    ):
        self.require_manager(actor)
        self.repository.lock()

        submission = self.repository.get(
            MarksSubmission, submission_id
        )

        if submission is None:
            raise AssessmentError(
                "Marks submission not found.", 404
            )

        if submission.status != "SUBMITTED":
            raise AssessmentError(
                "Only submitted marks can be reviewed.",
                409,
            )

        component = self.get_component(
            submission.component_id
        )

        examination = self.get_examination(
            component.examination_id
        )

        self.require_published(examination)

        remarks = (
            request.remarks.strip()
            if request.remarks
            else None
        )

        if approve:
            self.validate_completeness(
                component, examination
            )

        elif not remarks:
            raise AssessmentError(
                "Review remarks are required "
                "when returning marks."
            )

        submission.status = (
            "APPROVED" if approve else "RETURNED"
        )

        submission.reviewed_by = actor.id
        submission.reviewed_at = datetime.now(timezone.utc)
        submission.review_remarks = remarks

        self.repository.audit(
            actor.id,
            "MARKS_APPROVED" if approve else "MARKS_RETURNED",
            "MARKS_SUBMISSION",
            submission.id,
            {"remarks": remarks},
        )

        self.db.commit()
        return submission

    def list_submissions(self, actor, status=None):
        records = self.repository.list_submissions(status)

        if self.is_manager(actor):
            return records

        faculty = self.require_faculty(actor)
        allowed = []

        for record in records:

            if record.faculty_id != faculty.id:
                continue

            component = self.get_component(
                record.component_id
            )

            examination = self.get_examination(
                component.examination_id
            )

            if self.repository.is_assigned(
                faculty.id,
                component.course_id,
                examination.academic_term_id,
            ):
                allowed.append(record)

        return allowed