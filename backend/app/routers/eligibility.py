from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.eligibility import HallTicket
from app.security.dependencies import CurrentUser
from app.routers.examination import ExamUser
from app.repositories.eligibility import (
    EligibilityRepository,
)
from app.services.eligibility import (
    EligibilityService,
    EligibilityError,
)
from app.schemas.eligibility import (
    EligibilityRuleCreate,
    EligibilityRuleUpdate,
    EligibilityRuleResponse,
    EligibilityEvaluate,
    EligibilityResponse,
    HallTicketGenerate,
    HallTicketResponse,
    HallTicketDetailResponse,
)


router = APIRouter(
    prefix="/api/v1",
    tags=["Eligibility and Hall Tickets"],
)

DatabaseSession = Annotated[Session, Depends(get_db)]


def execute_operation(db, operation):
    try:
        return operation()

    except EligibilityError as exc:
        db.rollback()

        raise HTTPException(
            status_code=exc.status_code,
            detail=str(exc),
        ) from None


def require_student(db, current_user):

    if current_user.role.code != "STUDENT":
        raise HTTPException(
            status_code=403,
            detail="Student access required.",
        )

    student = EligibilityRepository(
        db
    ).student_for_user(current_user.id)

    if student is None:
        raise HTTPException(
            status_code=404,
            detail="Student profile not found.",
        )

    return student


@router.post(
    "/eligibility-rules",
    response_model=EligibilityRuleResponse,
    status_code=201,
)
def create_rule(
    request: EligibilityRuleCreate,
    current_user: ExamUser,
    db: DatabaseSession,
):
    return execute_operation(
        db,
        lambda: EligibilityService(db).create_rule(
            request, current_user
        ),
    )


@router.get(
    "/eligibility-rules",
    response_model=list[EligibilityRuleResponse],
)
def list_rules(
    current_user: ExamUser,
    db: DatabaseSession,
    examination_id: int | None = None,
):
    return EligibilityRepository(db).list_rules(
        examination_id
    )


@router.patch(
    "/eligibility-rules/{rule_id}",
    response_model=EligibilityRuleResponse,
)
def update_rule(
    rule_id: int,
    request: EligibilityRuleUpdate,
    current_user: ExamUser,
    db: DatabaseSession,
):
    return execute_operation(
        db,
        lambda: EligibilityService(db).update_rule(
            rule_id, request, current_user
        ),
    )


@router.post(
    "/eligibility/evaluate",
    response_model=EligibilityResponse,
)
def evaluate_eligibility(
    request: EligibilityEvaluate,
    current_user: ExamUser,
    db: DatabaseSession,
):
    return execute_operation(
        db,
        lambda: EligibilityService(db).evaluate(
            request, current_user
        ),
    )


@router.get(
    "/examinations/{examination_id}/eligibility",
    response_model=list[EligibilityResponse],
)
def examination_eligibility(
    examination_id: int,
    current_user: ExamUser,
    db: DatabaseSession,
):
    execute_operation(
        db,
        lambda: EligibilityService(db).get_examination(
            examination_id
        ),
    )

    return EligibilityRepository(db).list_eligibility(
        examination_id=examination_id
    )


@router.post(
    "/hall-tickets/generate",
    response_model=HallTicketDetailResponse,
    status_code=201,
)
def generate_ticket(
    request: HallTicketGenerate,
    current_user: ExamUser,
    db: DatabaseSession,
):
    return execute_operation(
        db,
        lambda: EligibilityService(db).generate_ticket(
            request, current_user
        ),
    )


@router.get(
    "/examinations/{examination_id}/hall-tickets",
    response_model=list[HallTicketResponse],
)
def examination_tickets(
    examination_id: int,
    current_user: ExamUser,
    db: DatabaseSession,
):
    execute_operation(
        db,
        lambda: EligibilityService(db).get_examination(
            examination_id
        ),
    )

    return EligibilityRepository(db).list_tickets(
        examination_id=examination_id
    )


@router.get(
    "/hall-tickets/{ticket_id}",
    response_model=HallTicketDetailResponse,
)
def get_ticket(
    ticket_id: int,
    current_user: CurrentUser,
    db: DatabaseSession,
):
    repository = EligibilityRepository(db)

    if current_user.role.code not in {
        "ADMIN", "EXAM_CELL", "STUDENT"
    }:
        raise HTTPException(
            status_code=403,
            detail="Hall ticket access denied.",
        )

    ticket = repository.get(HallTicket, ticket_id)

    if ticket is None:
        raise HTTPException(
            status_code=404,
            detail="Hall ticket not found.",
        )

    if current_user.role.code == "STUDENT":
        student = require_student(db, current_user)

        if ticket.student_id != student.id:
            raise HTTPException(
                status_code=403,
                detail="Hall ticket access denied.",
            )

    return execute_operation(
        db,
        lambda: EligibilityService(db).ticket_details(
            ticket_id
        ),
    )


@router.get(
    "/hall-tickets/{ticket_id}/pdf",
    response_class=Response,
    responses={200: {"content": {"application/pdf": {}}}},
)
def download_ticket_pdf(
    ticket_id: int,
    current_user: CurrentUser,
    db: DatabaseSession,
):
    # Reuse the exact access and student-ownership rules of the detail API.
    detail = get_ticket(ticket_id, current_user, db)
    ticket = HallTicketDetailResponse.model_validate(
        detail, from_attributes=True
    ).model_dump()
    if ticket["status"] != "ISSUED":
        raise HTTPException(409, "Only issued hall tickets can be downloaded.")

    from app.services.hall_ticket_pdf import build_hall_ticket_pdf
    return Response(
        content=build_hall_ticket_pdf(ticket),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="hall-ticket-{ticket_id}.pdf"',
            "Cache-Control": "no-store",
        },
    )


@router.post(
    "/hall-tickets/{ticket_id}/revoke",
    response_model=HallTicketResponse,
)
def revoke_ticket(
    ticket_id: int,
    current_user: ExamUser,
    db: DatabaseSession,
):
    return execute_operation(
        db,
        lambda: EligibilityService(db).revoke_ticket(
            ticket_id, current_user
        ),
    )


@router.get(
    "/student/eligibility",
    response_model=list[EligibilityResponse],
)
def student_eligibility(
    current_user: CurrentUser,
    db: DatabaseSession,
):
    student = require_student(db, current_user)

    return EligibilityRepository(db).list_eligibility(
        student_id=student.id
    )


@router.get(
    "/student/hall-tickets",
    response_model=list[HallTicketDetailResponse],
)
def student_tickets(
    current_user: CurrentUser,
    db: DatabaseSession,
):
    student = require_student(db, current_user)

    tickets = EligibilityRepository(db).list_tickets(
        student_id=student.id
    )

    service = EligibilityService(db)

    return [
        service.ticket_details(ticket.id)
        for ticket in tickets
    ]