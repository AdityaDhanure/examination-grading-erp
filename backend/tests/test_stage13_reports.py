"""Regression tests for read-only reports, audit access and PDF downloads."""
import csv
import io
from uuid import uuid4

import pytest
from sqlalchemy import select

from app.models.academic import Student
from app.models.auth import AuditLog
from app.models.examination import Examination, ExaminationSchedule
from app.models.eligibility import EligibilityRule, StudentEligibility, HallTicket, HallTicketItem
from app.services.reporting import csv_bytes, percentage

# Existing transaction-isolated fixtures.
from tests.test_eligibility_api import eligibility_data
from tests.test_results_api import (
    assessment_data, component_payload, component, marks_payload, saved_marks,
    submission, approved_submission, scheme_payload, scheme, complete_assessment,
    calculation_payload, calculated_result, submitted_result, approved_result, published_result,
)

REPORTS = "/api/v1/reports"


def test_reports_require_authentication(client):
    assert client.get(f"{REPORTS}/academic").status_code == 401


@pytest.mark.parametrize("fixture_name", ["student_user", "faculty_user"])
def test_reports_reject_non_managers(client, request, auth_headers, fixture_name):
    headers = auth_headers(request.getfixturevalue(fixture_name))
    assert client.get(f"{REPORTS}/academic", headers=headers).status_code == 403
    assert client.get(f"{REPORTS}/examinations/1/csv", headers=headers).status_code == 403


def test_academic_summary(client, exam_cell_user, auth_headers):
    response = client.get(f"{REPORTS}/academic", headers=auth_headers(exam_cell_user))
    assert response.status_code == 200, response.text
    totals = response.json()["totals"]
    assert totals["students"]["total"] >= totals["students"]["active"]
    assert totals["courses"]["total"] >= totals["courses"]["active"]
    assert "course_enrollments" in totals


def test_academic_csv(client, admin_user, auth_headers):
    response = client.get(f"{REPORTS}/academic/csv", headers=auth_headers(admin_user))
    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith("text/csv")
    rows = list(csv.reader(io.StringIO(response.content.decode("utf-8-sig"))))
    assert rows[0] == ["Section", "Item", "Metric", "Value"]
    assert any(row[:3] == ["Academic totals", "students", "total"] for row in rows)


def test_report_unknown_exam(client, exam_cell_user, auth_headers):
    response = client.get(f"{REPORTS}/examinations/2147483647", headers=auth_headers(exam_cell_user))
    assert response.status_code == 404


def test_draft_excluded_from_published_analytics(client, assessment_data, calculated_result):
    response = client.get(f"{REPORTS}/examinations/{calculated_result['examination_id']}", headers=assessment_data["exam_headers"])
    assert response.status_code == 200, response.text
    report = response.json()
    assert report["results"]["statuses"]["DRAFT"] >= 1
    assert report["summary"]["published_results"] == 0
    assert report["results"]["pass_percentage"] is None
    assert report["results"]["average_sgpa"] is None
    assert report["results"]["grade_distribution"] == []


def test_published_result_analytics_and_csv(client, assessment_data, published_result):
    path = f"{REPORTS}/examinations/{published_result['examination_id']}"
    headers = assessment_data["exam_headers"]
    response = client.get(path, headers=headers)
    assert response.status_code == 200, response.text
    report = response.json()
    assert report["summary"]["published_results"] == 1
    assert report["results"]["published_outcomes"]["PASS"] == 1
    assert report["results"]["pass_percentage"] == 100
    assert report["results"]["average_sgpa"] == pytest.approx(float(published_result["sgpa"]))
    assert sum(item["count"] for item in report["results"]["grade_distribution"]) == 1
    assert report["assessment"]["components"] >= 2
    assert report["assessment"]["submissions"]["APPROVED"] >= 2
    response = client.get(path + "/csv", headers=headers)
    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith("text/csv")
    assert b"Published analytics" in response.content


@pytest.mark.parametrize("fixture_name", ["exam_cell_user", "faculty_user", "student_user"])
def test_audit_logs_admin_only(client, request, auth_headers, fixture_name):
    response = client.get(f"{REPORTS}/audit-logs", headers=auth_headers(request.getfixturevalue(fixture_name)))
    assert response.status_code == 403


def test_audit_filters_pagination_and_redaction(client, db_session, admin_user, auth_headers):
    action = "REPORT_TEST_" + uuid4().hex[:12]
    db_session.add(AuditLog(user_id=admin_user.id, action=action, entity_type="REPORT_TEST",
                            entity_id=123, details={"password": "synthetic-test-value"}))
    db_session.flush()
    response = client.get(f"{REPORTS}/audit-logs", headers=auth_headers(admin_user),
                          params={"q": action, "action": action, "entity_type": "REPORT_TEST", "page_size": 1})
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["total"] == 1
    assert len(data["items"]) == 1
    assert data["items"][0]["action"] == action
    assert data["items"][0]["entity_id"] == 123
    assert "details" not in data["items"][0]
    assert "synthetic-test-value" not in response.text


def test_audit_invalid_date_range(client, admin_user, auth_headers):
    response = client.get(f"{REPORTS}/audit-logs", headers=auth_headers(admin_user),
                          params={"date_from": "2027-02-01", "date_to": "2027-01-01"})
    assert response.status_code == 400


def test_csv_formula_protection():
    rows = list(csv.reader(io.StringIO(csv_bytes([("Test", "=1+1", "count", 3)]).decode("utf-8-sig"))))
    assert rows[1] == ["Test", "'=1+1", "count", "3"]
    assert percentage(1, 3) == 33.33
    assert percentage(0, 0) is None


@pytest.fixture
def pdf_ticket(db_session, eligibility_data, exam_cell_user, student_user):
    """Use the fresh exam/student prepared by the eligibility fixture."""
    student = db_session.scalar(select(Student).where(Student.user_id == student_user.id))
    exam = db_session.scalar(select(Examination).where(
        Examination.created_by == exam_cell_user.id, Examination.code.like("EL-%"),
    ).order_by(Examination.id.desc()))
    assert student is not None and exam is not None
    schedule = db_session.scalar(select(ExaminationSchedule).where(
        ExaminationSchedule.examination_id == exam.id).order_by(ExaminationSchedule.id))
    assert schedule is not None
    rule = db_session.scalar(select(EligibilityRule).where(
        EligibilityRule.examination_id == exam.id, EligibilityRule.programme_id == student.programme_id))
    if rule is None:
        rule = EligibilityRule(examination_id=exam.id, programme_id=student.programme_id,
                               minimum_attendance=75, require_fee_clearance=False, require_registration=False,
                               is_active=True)
        db_session.add(rule)
        db_session.flush()
    evaluation = db_session.scalar(select(StudentEligibility).where(
        StudentEligibility.student_id == student.id, StudentEligibility.schedule_id == schedule.id))
    if evaluation is None:
        evaluation = StudentEligibility(student_id=student.id, schedule_id=schedule.id, rule_id=rule.id,
                                        status="ELIGIBLE", attendance_percentage=90,
                                        evaluated_by=exam_cell_user.id)
        db_session.add(evaluation)
        db_session.flush()
    else:
        evaluation.status = "ELIGIBLE"
    ticket = HallTicket(ticket_number="PDF-" + uuid4().hex, student_id=student.id,
                        examination_id=exam.id, issued_by=exam_cell_user.id, status="ISSUED")
    db_session.add(ticket)
    db_session.flush()
    db_session.add(HallTicketItem(hall_ticket_id=ticket.id, schedule_id=schedule.id,
                                 eligibility_id=evaluation.id))
    db_session.flush()
    return ticket


def test_hall_ticket_pdf_download(client, pdf_ticket, student_user, auth_headers):
    response = client.get(f"/api/v1/hall-tickets/{pdf_ticket.id}/pdf", headers=auth_headers(student_user))
    assert response.status_code == 200, response.text
    assert response.headers["content-type"] == "application/pdf"
    assert "attachment" in response.headers["content-disposition"]
    assert response.content.startswith(b"%PDF-")
    assert response.content.rstrip().endswith(b"%%EOF")


def test_hall_ticket_pdf_manager_access(client, pdf_ticket, admin_user, auth_headers):
    response = client.get(f"/api/v1/hall-tickets/{pdf_ticket.id}/pdf", headers=auth_headers(admin_user))
    assert response.status_code == 200, response.text
    assert response.content.startswith(b"%PDF-")


def test_hall_ticket_pdf_rejects_faculty_and_anonymous(client, pdf_ticket, faculty_user, auth_headers):
    path = f"/api/v1/hall-tickets/{pdf_ticket.id}/pdf"
    assert client.get(path).status_code == 401
    assert client.get(path, headers=auth_headers(faculty_user)).status_code == 403


def test_revoked_ticket_cannot_download(client, pdf_ticket, db_session, student_user, auth_headers):
    pdf_ticket.status = "REVOKED"
    db_session.flush()
    response = client.get(f"/api/v1/hall-tickets/{pdf_ticket.id}/pdf", headers=auth_headers(student_user))
    assert response.status_code == 409


def test_eligibility_report_counts_pending_and_eligible(client, pdf_ticket, exam_cell_user, auth_headers):
    response = client.get(f"{REPORTS}/examinations/{pdf_ticket.examination_id}", headers=auth_headers(exam_cell_user))
    assert response.status_code == 200, response.text
    report = response.json()
    data = report["eligibility"]
    assert data["eligible"] >= 1
    assert data["pending"] >= 1
    assert data["eligible"] + data["ineligible"] + data["pending"] == report["summary"]["expected_eligibility_evaluations"]
    assert sum(data["students"].values()) == report["summary"]["students_with_schedules"]
    assert report["hall_tickets"]["ISSUED"] == 1
