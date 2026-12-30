from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.models.auth import User, AuditLog
from app.models.academic import (
    Student,
    Faculty,
    Course,
    CourseEnrollment,
    FacultyAssignment,
)
from app.models.assessment import (
    AssessmentComponent,
    MarksSubmission,
    StudentMark,
)


class AssessmentRepository:

    def __init__(self, db: Session):
        self.db = db

    def lock(self):
        self.db.execute(
            text("SELECT pg_advisory_xact_lock(73003)")
        )

    def get(self, model, record_id):
        return self.db.get(model, record_id)

    def add(self, record):
        self.db.add(record)
        self.db.flush()
        return record

    def faculty_for_user(self, user_id):
        return self.db.scalar(
            select(Faculty).where(
                Faculty.user_id == user_id,
                Faculty.is_active.is_(True),
            )
        )

    def is_assigned(self, faculty_id, course_id, term_id):
        return self.db.scalar(
            select(FacultyAssignment.id).where(
                FacultyAssignment.faculty_id == faculty_id,
                FacultyAssignment.course_id == course_id,
                FacultyAssignment.academic_term_id == term_id,
                FacultyAssignment.is_active.is_(True),
            )
        ) is not None

    def faculty_assignments(self, faculty_id):
        query = (
            select(FacultyAssignment, Course)
            .join(
                Course,
                Course.id == FacultyAssignment.course_id,
            )
            .where(
                FacultyAssignment.faculty_id == faculty_id,
                FacultyAssignment.is_active.is_(True),
                Course.is_active.is_(True),
            )
            .order_by(Course.code)
        )

        return self.db.execute(query).all()

    def list_components(
        self,
        examination_id=None,
        course_id=None,
    ):
        query = select(AssessmentComponent)

        if examination_id is not None:
            query = query.where(
                AssessmentComponent.examination_id
                == examination_id
            )

        if course_id is not None:
            query = query.where(
                AssessmentComponent.course_id == course_id
            )

        return self.db.scalars(
            query.order_by(AssessmentComponent.id)
        ).all()

    def enrolled_students(self, course_id, term_id):
        query = (
            select(Student, User.full_name)
            .join(User, User.id == Student.user_id)
            .join(
                CourseEnrollment,
                CourseEnrollment.student_id == Student.id,
            )
            .where(
                CourseEnrollment.course_id == course_id,
                CourseEnrollment.academic_term_id == term_id,
                CourseEnrollment.status == "ENROLLED",
                Student.is_active.is_(True),
            )
            .order_by(Student.roll_number)
        )

        return self.db.execute(query).all()

    def enrolled_student_ids(self, course_id, term_id):
        return {
            student.id
            for student, _
            in self.enrolled_students(course_id, term_id)
        }

    def find_submission(self, component_id):
        return self.db.scalar(
            select(MarksSubmission).where(
                MarksSubmission.component_id == component_id
            )
        )

    def list_submissions(self, status=None):
        query = select(MarksSubmission)

        if status is not None:
            query = query.where(
                MarksSubmission.status == status
            )

        return self.db.scalars(
            query.order_by(MarksSubmission.id)
        ).all()

    def list_marks(self, component_id):
        return self.db.scalars(
            select(StudentMark)
            .where(
                StudentMark.component_id == component_id
            )
            .order_by(StudentMark.student_id)
        ).all()

    def find_mark(self, component_id, student_id):
        return self.db.scalar(
            select(StudentMark).where(
                StudentMark.component_id == component_id,
                StudentMark.student_id == student_id,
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