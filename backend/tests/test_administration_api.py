"""Stage 12 regression tests using the existing rollback test fixtures."""
from uuid import uuid4
from sqlalchemy import select
from app.models.auth import AuditLog

def test_admin_create_edit_department(client, admin_user, auth_headers, db_session):
    headers = auth_headers(admin_user)
    code = "D-" + uuid4().hex[:12]
    url = "/api/v1/academic/departments"
    response = client.post(url, headers=headers, json={"code": code, "name": code})
    assert response.status_code == 201, response.text
    identity = response.json()["id"]
    response = client.patch(f"{url}/{identity}", headers=headers, json={"name": code + " Updated"})
    assert response.status_code == 200, response.text
    response = client.get(url, headers=headers)
    assert any(item["id"] == identity and item["name"] == code + " Updated" for item in response.json())
    assert db_session.scalar(select(AuditLog.id).where(AuditLog.action == "ACADEMIC_RECORD_UPDATED", AuditLog.entity_id == identity)) is not None

def test_invalid_term(client, admin_user, auth_headers):
    response = client.post("/api/v1/academic/terms", headers=auth_headers(admin_user), json={
        "academic_year": "2026-2027", "term_number": 1, "start_date": "2027-01-01", "end_date": "2026-01-01"
    })
    assert response.status_code == 422

def test_student_cannot_manage_academic(client, student_user, auth_headers):
    response = client.post("/api/v1/academic/departments", headers=auth_headers(student_user), json={"code": "T", "name": "Test"})
    assert response.status_code == 403

def test_reset_password_revokes_old_token(client, admin_user, student_user, auth_headers, db_session):
    old_headers = auth_headers(student_user)
    admin_headers = auth_headers(admin_user)
    new_password = "Test-" + uuid4().hex
    response = client.post(f"/api/v1/users/{student_user.id}/reset-password", headers=admin_headers, json={"new_password": new_password})
    assert response.status_code == 200, response.text
    assert client.get("/api/v1/auth/me", headers=old_headers).status_code == 401
    response = client.post("/api/v1/auth/login", json={"email": student_user.email, "password": new_password})
    assert response.status_code == 200, response.text
    fresh = {"Authorization": "Bearer " + response.json()["access_token"]}
    assert client.get("/api/v1/auth/me", headers=fresh).status_code == 200
    assert db_session.scalar(select(AuditLog.id).where(AuditLog.action == "PASSWORD_RESET", AuditLog.entity_id == student_user.id)) is not None

def test_student_cannot_reset_password(client, student_user, auth_headers):
    response = client.post(f"/api/v1/users/{student_user.id}/reset-password", headers=auth_headers(student_user), json={"new_password": "NewPassword@2027"})
    assert response.status_code == 403

def test_admin_cannot_reset_self(client, admin_user, auth_headers):
    response = client.post(f"/api/v1/users/{admin_user.id}/reset-password", headers=auth_headers(admin_user), json={"new_password": "NewPassword@2027"})
    assert response.status_code == 400

# Reuse the existing assessment fixture: it creates a scheduled examination,
# course enrollments, and an examination-cell account.
from tests.test_assessment_api import assessment_data

def test_timetable_completeness_requires_authorization(client, assessment_data, student_user, auth_headers):
    path = f"/api/v1/examinations/{assessment_data['exam_id']}/completeness"
    assert client.get(path).status_code == 401
    assert client.get(path, headers=auth_headers(student_user)).status_code == 403
    response = client.get(path, headers=assessment_data["exam_headers"])
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["expected_count"] >= 1
    assert "missing_courses" in data

def test_reopen_and_republish(client, db_session, assessment_data):
    from app.models.examination import Examination
    from app.models.academic import Course, CourseEnrollment
    exam = db_session.get(Examination, assessment_data["exam_id"])
    existing_course = db_session.get(Course, assessment_data["course_id"])
    missing = Course(
        programme_id=existing_course.programme_id,
        code="MISSING-" + uuid4().hex[:12],
        name="Intentionally unscheduled course",
        credits=existing_course.credits,
        semester_number=existing_course.semester_number,
        course_type=existing_course.course_type,
        is_active=True,
    )
    db_session.add(missing)
    db_session.flush()
    db_session.add(CourseEnrollment(
        student_id=assessment_data["student_ids"][0],
        course_id=missing.id,
        academic_term_id=exam.academic_term_id,
        status="ENROLLED",
    ))
    exam.status = "PUBLISHED"
    db_session.flush()
    path = f"/api/v1/examinations/{exam.id}"
    headers = assessment_data["exam_headers"]
    response = client.post(path + "/reopen", headers=headers, json={"reason": "Correct missing course timetable."})
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "SCHEDULED"
    response = client.get(path + "/completeness", headers=headers)
    assert response.status_code == 200
    assert not response.json()["complete"]
    assert missing.id in [item["id"] for item in response.json()["missing_courses"]]
    result = client.post(path + "/publish", headers=headers)
    assert result.status_code == 409, result.text

def test_reopen_needs_reason(client, assessment_data):
    response = client.post(f"/api/v1/examinations/{assessment_data['exam_id']}/reopen", headers=assessment_data["exam_headers"], json={"reason": " "})
    assert response.status_code == 422
