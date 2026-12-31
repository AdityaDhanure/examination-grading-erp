from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.models.auth import AuditLog
from app.models.academic import (
    Student,
    Course,
    CourseEnrollment,
)
from app.models.examination import ExaminationSchedule
from app.models.assessment import (
    AssessmentComponent,
    MarksSubmission,
    StudentMark,
)
from app.models.results import (
    GradingScheme,
    GradeBand,
    StudentResult,
    CourseResult,
)


class ResultRepository:

    def __init__(self, db: Session):
        self.db = db

    def lock(self):
        self.db.execute(
            text("SELECT pg_advisory_xact_lock(73004)")
        )

    def get(self, model, record_id):
        return self.db.get(model, record_id)

    def add(self, record):
        self.db.add(record)
        self.db.flush()
        return record

    def find_scheme(self, programme_id, code):
        return self.db.scalar(
            select(GradingScheme).where(
                GradingScheme.programme_id == programme_id,
                GradingScheme.code == code,
            )
        )

    def list_schemes(self, programme_id=None):
        query = select(GradingScheme)

        if programme_id is not None:
            query = query.where(
                GradingScheme.programme_id == programme_id
            )

        return self.db.scalars(
            query.order_by(GradingScheme.id)
        ).all()

    def grade_bands(self, scheme_id):
        return self.db.scalars(
            select(GradeBand)
            .where(
                GradeBand.grading_scheme_id == scheme_id
            )
            .order_by(GradeBand.minimum_percentage)
        ).all()

    def applicable_courses(
        self, student_id, examination_id, term_id
    ):
        query = (
            select(Course)
            .join(
                CourseEnrollment,
                CourseEnrollment.course_id == Course.id,
            )
            .join(
                ExaminationSchedule,
                ExaminationSchedule.course_id == Course.id,
            )
            .where(
                CourseEnrollment.student_id == student_id,
                CourseEnrollment.academic_term_id == term_id,
                CourseEnrollment.status == "ENROLLED",
                ExaminationSchedule.examination_id
                == examination_id,
                ExaminationSchedule.status.in_(
                    ["SCHEDULED", "COMPLETED"]
                ),
            )
            .order_by(Course.id)
        )

        return self.db.scalars(query).all()

    def components(self, examination_id, course_id):
        return self.db.scalars(
            select(AssessmentComponent).where(
                AssessmentComponent.examination_id
                == examination_id,
                AssessmentComponent.course_id == course_id,
            )
        ).all()

    def submission(self, component_id):
        return self.db.scalar(
            select(MarksSubmission).where(
                MarksSubmission.component_id == component_id
            )
        )

    def student_mark(self, component_id, student_id):
        return self.db.scalar(
            select(StudentMark).where(
                StudentMark.component_id == component_id,
                StudentMark.student_id == student_id,
            )
        )

    def find_result(self, student_id, examination_id):
        return self.db.scalar(
            select(StudentResult).where(
                StudentResult.student_id == student_id,
                StudentResult.examination_id == examination_id,
            )
        )

    def list_results(
        self,
        examination_id=None,
        student_id=None,
        status=None,
    ):
        query = select(StudentResult)

        if examination_id is not None:
            query = query.where(
                StudentResult.examination_id == examination_id
            )

        if student_id is not None:
            query = query.where(
                StudentResult.student_id == student_id
            )

        if status is not None:
            query = query.where(
                StudentResult.status == status
            )

        return self.db.scalars(
            query.order_by(StudentResult.id)
        ).all()

    def course_results(self, result_id):
        query = (
            select(CourseResult, Course)
            .join(
                Course,
                Course.id == CourseResult.course_id,
            )
            .where(
                CourseResult.student_result_id == result_id
            )
            .order_by(Course.code)
        )

        return self.db.execute(query).all()

    def student_for_user(self, user_id):
        return self.db.scalar(
            select(Student).where(
                Student.user_id == user_id,
                Student.is_active.is_(True),
            )
        )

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