from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.security.dependencies import CurrentUser
from app.routers.examination import ExamUser

from app.repositories.results import ResultRepository
from app.services.results import ResultService, ResultError

from app.schemas.results import (
    GradingSchemeCreate,
    GradingSchemeResponse,
    GradingSchemeDetailResponse,
    ResultCalculate,
    ResultReview,
    StudentResultResponse,
    StudentResultDetailResponse,
)


router = APIRouter(
    prefix="/api/v1",
    tags=["Grading and Results"],
)

DatabaseSession = Annotated[Session, Depends(get_db)]


def execute_operation(db, operation):

    try:
        return operation()

    except ResultError as exc:

        db.rollback()

        raise HTTPException(
            status_code=exc.status_code,
            detail=str(exc),
        ) from None


def require_student(db, actor):

    if actor.role.code != "STUDENT":
        raise HTTPException(
            status_code=403,
            detail="Student access required.",
        )

    student = ResultRepository(db).student_for_user(
        actor.id
    )

    if student is None:
        raise HTTPException(
            status_code=404,
            detail="Student profile not found.",
        )

    return student


@router.post(
    "/grading-schemes",
    response_model=GradingSchemeDetailResponse,
    status_code=201,
)
def create_scheme(
    request: GradingSchemeCreate,
    current_user: ExamUser,
    db: DatabaseSession,
):
    return execute_operation(
        db,
        lambda: ResultService(db).create_scheme(
            request, current_user
        ),
    )


@router.get(
    "/grading-schemes",
    response_model=list[GradingSchemeResponse],
)
def list_schemes(
    current_user: ExamUser,
    db: DatabaseSession,
    programme_id: int | None = None,
):
    return ResultRepository(db).list_schemes(
        programme_id
    )


@router.get(
    "/grading-schemes/{scheme_id}",
    response_model=GradingSchemeDetailResponse,
)
def get_scheme(
    scheme_id: int,
    current_user: ExamUser,
    db: DatabaseSession,
):
    return execute_operation(
        db,
        lambda: ResultService(db).scheme_details(
            scheme_id
        ),
    )


@router.post(
    "/results/calculate",
    response_model=StudentResultDetailResponse,
)
def calculate_result(
    request: ResultCalculate,
    current_user: ExamUser,
    db: DatabaseSession,
):
    return execute_operation(
        db,
        lambda: ResultService(db).calculate_result(
            request, current_user
        ),
    )


@router.get(
    "/results",
    response_model=list[StudentResultResponse],
)
def list_results(
    current_user: ExamUser,
    db: DatabaseSession,
    examination_id: int | None = None,
    student_id: int | None = None,
    status: Literal[
        "DRAFT",
        "UNDER_REVIEW",
        "APPROVED",
        "RETURNED",
        "PUBLISHED",
    ] | None = None,
):
    return ResultRepository(db).list_results(
        examination_id,
        student_id,
        status,
    )


@router.get(
    "/results/{result_id}",
    response_model=StudentResultDetailResponse,
)
def get_result(
    result_id: int,
    current_user: CurrentUser,
    db: DatabaseSession,
):
    service = ResultService(db)

    if current_user.role.code not in {
        "ADMIN", "EXAM_CELL", "STUDENT"
    }:
        raise HTTPException(
            status_code=403,
            detail="Result access denied.",
        )

    result = execute_operation(
        db,
        lambda: service.get_result(result_id),
    )

    if current_user.role.code == "STUDENT":

        student = require_student(db, current_user)

        if (
            result.student_id != student.id
            or result.status != "PUBLISHED"
        ):
            raise HTTPException(
                status_code=403,
                detail="Result access denied.",
            )

    return execute_operation(
        db,
        lambda: service.result_details(result_id),
    )


@router.get(
    "/results/{result_id}/pdf",
    response_class=Response,
    responses={200: {"content": {"application/pdf": {}}}},
)
def download_grade_card_pdf(
    result_id: int,
    current_user: CurrentUser,
    db: DatabaseSession,
):
    # Preserve the existing result ownership and role authorization rules.
    detail = get_result(result_id, current_user, db)
    result = StudentResultDetailResponse.model_validate(
        detail, from_attributes=True
    ).model_dump()
    if result["status"] != "PUBLISHED":
        raise HTTPException(409, "Only published grade cards can be downloaded.")

    from app.services.grade_card_pdf import build_grade_card_pdf
    return Response(
        content=build_grade_card_pdf(result),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="grade-card-{result_id}.pdf"',
            "Cache-Control": "no-store",
        },
    )


@router.post(
    "/results/{result_id}/submit",
    response_model=StudentResultResponse,
)
def submit_result(
    result_id: int,
    current_user: ExamUser,
    db: DatabaseSession,
):
    return execute_operation(
        db,
        lambda: ResultService(db).transition_result(
            result_id, current_user, "submit"
        ),
    )


@router.post(
    "/results/{result_id}/approve",
    response_model=StudentResultResponse,
)
def approve_result(
    result_id: int,
    request: ResultReview,
    current_user: ExamUser,
    db: DatabaseSession,
):
    return execute_operation(
        db,
        lambda: ResultService(db).transition_result(
            result_id,
            current_user,
            "approve",
            request.remarks,
        ),
    )


@router.post(
    "/results/{result_id}/return",
    response_model=StudentResultResponse,
)
def return_result(
    result_id: int,
    request: ResultReview,
    current_user: ExamUser,
    db: DatabaseSession,
):
    return execute_operation(
        db,
        lambda: ResultService(db).transition_result(
            result_id,
            current_user,
            "return",
            request.remarks,
        ),
    )


@router.post(
    "/results/{result_id}/publish",
    response_model=StudentResultResponse,
)
def publish_result(
    result_id: int,
    current_user: ExamUser,
    db: DatabaseSession,
):
    return execute_operation(
        db,
        lambda: ResultService(db).transition_result(
            result_id, current_user, "publish"
        ),
    )


@router.get(
    "/student/results",
    response_model=list[StudentResultDetailResponse],
)
def student_results(
    current_user: CurrentUser,
    db: DatabaseSession,
):
    student = require_student(db, current_user)

    records = ResultRepository(db).list_results(
        student_id=student.id,
        status="PUBLISHED",
    )

    service = ResultService(db)

    return [
        service.result_details(result.id)
        for result in records
    ]