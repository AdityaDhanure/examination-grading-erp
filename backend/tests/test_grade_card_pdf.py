"""Tests for the grade-card PDF endpoint and its existing result permissions."""
from app.models.academic import Student
from tests.test_results_api import (
    assessment_data, component_payload, component, marks_payload, saved_marks,
    submission, approved_submission, scheme_payload, scheme, complete_assessment,
    calculation_payload, calculated_result, submitted_result, approved_result, published_result,
)

def path(result):
    return f"/api/v1/results/{result['id']}/pdf"

def assert_pdf(response):
    assert response.status_code == 200, response.text
    assert response.headers["content-type"] == "application/pdf"
    assert "attachment" in response.headers["content-disposition"]
    assert response.content.startswith(b"%PDF-")
    assert response.content.rstrip().endswith(b"%%EOF")

def test_grade_card_pdf_manager(client, assessment_data, published_result):
    assert_pdf(client.get(path(published_result), headers=assessment_data["exam_headers"]))

def test_grade_card_pdf_student_owner(client, db_session, student_user, auth_headers, published_result):
    student = db_session.get(Student, published_result["student_id"])
    student.user_id = student_user.id
    db_session.flush()
    assert_pdf(client.get(path(published_result), headers=auth_headers(student_user)))

def test_grade_card_pdf_draft_manager_rejected(client, assessment_data, calculated_result):
    response = client.get(path(calculated_result), headers=assessment_data["exam_headers"])
    assert response.status_code == 409

def test_grade_card_pdf_draft_student_rejected(client, db_session, student_user, auth_headers, calculated_result):
    student = db_session.get(Student, calculated_result["student_id"])
    student.user_id = student_user.id
    db_session.flush()
    response = client.get(path(calculated_result), headers=auth_headers(student_user))
    assert response.status_code == 403

def test_grade_card_pdf_faculty_and_anonymous_rejected(client, assessment_data, published_result):
    assert client.get(path(published_result)).status_code == 401
    assert client.get(path(published_result), headers=assessment_data["faculty_headers"]).status_code == 403

def test_grade_card_pdf_other_student_rejected(client, db_session, student_user, auth_headers, published_result):
    from uuid import uuid4
    owner = db_session.get(Student, published_result["student_id"])
    other = Student(user_id=student_user.id, programme_id=owner.programme_id,
                    registration_number=f"PDF-{uuid4().hex[:12]}", roll_number="OTHER",
                    admission_year=2026, current_semester=1, is_active=True)
    db_session.add(other)
    db_session.flush()
    response = client.get(path(published_result), headers=auth_headers(student_user))
    assert response.status_code == 403
