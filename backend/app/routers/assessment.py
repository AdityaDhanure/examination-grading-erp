from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.security.dependencies import CurrentUser

from app.repositories.assessment import (
    AssessmentRepository,
)
from app.services.assessment import (
    AssessmentService,
    AssessmentError,
)
from app.schemas.assessment import (
    ComponentCreate,
    ComponentUpdate,
    ComponentResponse,
    BulkMarksRequest,
    MarkResponse,
    SubmissionResponse,
    ReviewRequest,
    StudentAssessmentResponse,
    FacultyCourseResponse,
)


router = APIRouter(
    prefix="/api/v1",
    tags=["Assessment and Marks"],
)

DatabaseSession = Annotated[Session, Depends(get_db)]


def execute_operation(db, operation):
    try:
        return operation()

    except AssessmentError as exc:
        db.rollback()

        raise HTTPException(
            status_code=exc.status_code,
            detail=str(exc),
        ) from None


@router.post(
    "/assessment-components",
    response_model=ComponentResponse,
    status_code=201,
)
def create_component(
    request: ComponentCreate,
    current_user: CurrentUser,
    db: DatabaseSession,
):
    return execute_operation(
        db,
        lambda: AssessmentService(db).create_component(
            request, current_user
        ),
    )


@router.get(
    "/assessment-components",
    response_model=list[ComponentResponse],
)
def list_components(
    current_user: CurrentUser,
    db: DatabaseSession,
    examination_id: int | None = None,
    course_id: int | None = None,
):
    return execute_operation(
        db,
        lambda: AssessmentService(db).list_components(
            current_user, examination_id, course_id
        ),
    )


@router.get(
    "/assessment-components/{component_id}",
    response_model=ComponentResponse,
)
def get_component(
    component_id: int,
    current_user: CurrentUser,
    db: DatabaseSession,
):
    def operation():
        service = AssessmentService(db)
        component = service.get_component(component_id)

        service.require_component_access(
            component, current_user
        )

        return component

    return execute_operation(db, operation)


@router.patch(
    "/assessment-components/{component_id}",
    response_model=ComponentResponse,
)
def update_component(
    component_id: int,
    request: ComponentUpdate,
    current_user: CurrentUser,
    db: DatabaseSession,
):
    return execute_operation(
        db,
        lambda: AssessmentService(db).update_component(
            component_id, request, current_user
        ),
    )


@router.get(
    "/faculty/assignments",
    response_model=list[FacultyCourseResponse],
)
def faculty_assignments(
    current_user: CurrentUser,
    db: DatabaseSession,
):
    def operation():
        service = AssessmentService(db)

        faculty = service.require_faculty(current_user)

        records = AssessmentRepository(
            db
        ).faculty_assignments(faculty.id)

        return [
            FacultyCourseResponse(
                assignment_id=assignment.id,
                faculty_id=faculty.id,
                course_id=course.id,
                course_code=course.code,
                course_name=course.name,
                academic_term_id=assignment.academic_term_id,
            )
            for assignment, course in records
        ]

    return execute_operation(db, operation)


@router.get(
    "/assessment-components/{component_id}/students",
    response_model=list[StudentAssessmentResponse],
)
def component_students(
    component_id: int,
    current_user: CurrentUser,
    db: DatabaseSession,
):
    def operation():
        service = AssessmentService(db)

        component = service.get_component(component_id)

        examination = service.require_component_access(
            component, current_user
        )

        records = AssessmentRepository(
            db
        ).enrolled_students(
            component.course_id,
            examination.academic_term_id,
        )

        return [
            StudentAssessmentResponse(
                student_id=student.id,
                full_name=full_name,
                registration_number=student.registration_number,
                roll_number=student.roll_number,
            )
            for student, full_name in records
        ]

    return execute_operation(db, operation)


@router.post(
    "/assessment-components/{component_id}/marks",
    response_model=list[MarkResponse],
)
def enter_marks(
    component_id: int,
    request: BulkMarksRequest,
    current_user: CurrentUser,
    db: DatabaseSession,
):
    return execute_operation(
        db,
        lambda: AssessmentService(db).enter_marks(
            component_id, request, current_user
        ),
    )


@router.get(
    "/assessment-components/{component_id}/marks",
    response_model=list[MarkResponse],
)
def list_marks(
    component_id: int,
    current_user: CurrentUser,
    db: DatabaseSession,
):
    def operation():
        service = AssessmentService(db)

        component = service.get_component(component_id)

        service.require_component_access(
            component, current_user
        )

        return AssessmentRepository(db).list_marks(
            component.id
        )

    return execute_operation(db, operation)


@router.post(
    "/assessment-components/{component_id}/submit",
    response_model=SubmissionResponse,
)
def submit_marks(
    component_id: int,
    current_user: CurrentUser,
    db: DatabaseSession,
):
    return execute_operation(
        db,
        lambda: AssessmentService(db).submit_marks(
            component_id, current_user
        ),
    )


@router.get(
    "/marks-submissions",
    response_model=list[SubmissionResponse],
)
def list_submissions(
    current_user: CurrentUser,
    db: DatabaseSession,
    status: Literal[
        "DRAFT",
        "SUBMITTED",
        "APPROVED",
        "RETURNED",
    ] | None = None,
):
    return execute_operation(
        db,
        lambda: AssessmentService(db).list_submissions(
            current_user, status
        ),
    )


@router.post(
    "/marks-submissions/{submission_id}/approve",
    response_model=SubmissionResponse,
)
def approve_submission(
    submission_id: int,
    request: ReviewRequest,
    current_user: CurrentUser,
    db: DatabaseSession,
):
    return execute_operation(
        db,
        lambda: AssessmentService(db).review_submission(
            submission_id,
            request,
            current_user,
            approve=True,
        ),
    )


@router.post(
    "/marks-submissions/{submission_id}/return",
    response_model=SubmissionResponse,
)
def return_submission(
    submission_id: int,
    request: ReviewRequest,
    current_user: CurrentUser,
    db: DatabaseSession,
):
    return execute_operation(
        db,
        lambda: AssessmentService(db).review_submission(
            submission_id,
            request,
            current_user,
            approve=False,
        ),
    )