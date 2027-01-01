"""Read-only management reports, CSV exports and administrative audit history."""
from datetime import date
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Response

from app.models.examination import Examination
from app.routers.examination import DatabaseSession, ExamUser
from app.security.dependencies import AdminUser
from app.services.reporting import (
    academic_csv, academic_report, audit_history, exam_csv, examination_report,
)

router = APIRouter(prefix="/api/v1/reports", tags=["Reports and Audit"])


def load_exam(db, examination_id):
    exam = db.get(Examination, examination_id)
    if exam is None:
        raise HTTPException(404, "Examination not found.")
    return exam


def csv_response(content, filename):
    return Response(content, media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="{filename}"', "Cache-Control": "no-store"})


@router.get("/examinations/{examination_id}")
def get_exam_report(examination_id: int, current_user: ExamUser, db: DatabaseSession):
    return examination_report(db, load_exam(db, examination_id))


@router.get("/examinations/{examination_id}/csv")
def download_exam_report(examination_id: int, current_user: ExamUser, db: DatabaseSession):
    report = examination_report(db, load_exam(db, examination_id))
    return csv_response(exam_csv(report), f"examination-{examination_id}-report.csv")


@router.get("/academic")
def get_academic_report(current_user: ExamUser, db: DatabaseSession):
    return academic_report(db)


@router.get("/academic/csv")
def download_academic_report(current_user: ExamUser, db: DatabaseSession):
    return csv_response(academic_csv(academic_report(db)), "academic-summary.csv")


@router.get("/audit-logs")
def list_audit_logs(
    current_user: AdminUser, db: DatabaseSession,
    page: Annotated[int, Query(ge=1, le=1000000)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 25,
    q: Annotated[str | None, Query(max_length=100)] = None,
    action: Annotated[str | None, Query(max_length=100)] = None,
    entity_type: Annotated[str | None, Query(max_length=100)] = None,
    date_from: date | None = None, date_to: date | None = None,
):
    if date_from and date_to and date_from > date_to:
        raise HTTPException(400, "From date must not be after To date.")
    return audit_history(db, page=page, page_size=page_size, q=q, action=action,
                         entity_type=entity_type, date_from=date_from, date_to=date_to)
