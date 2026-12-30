from datetime import timedelta
from uuid import uuid4

import pytest
from sqlalchemy import select

from app.models.auth import AuditLog
from app.models.academic import (
    AcademicTerm,
    Course,
    Programme,
    Faculty,
    FacultyAssignment,
    CourseEnrollment,
)
from app.models.examination import ExaminationRoom


COMPONENTS = "/api/v1/assessment-components"
SUBMISSIONS = "/api/v1/marks-submissions"
EXAMS = "/api/v1/examinations"


@pytest.fixture
def assessment_data(
    client,
    db_session,
    faculty_user,
    exam_cell_user,
    auth_headers,
):
    exam_headers = auth_headers(exam_cell_user)
    faculty_headers = auth_headers(faculty_user)

    term = db_session.scalar(
        select(AcademicTerm).where(
            AcademicTerm.academic_year == "2026-2027",
            AcademicTerm.term_number == 1,
        )
    )

    course = db_session.scalar(
        select(Course).where(
            Course.code == "COCE5011T"
        )
    )

    room = db_session.scalar(
        select(ExaminationRoom).where(
            ExaminationRoom.room_code == "R101"
        )
    )

    assert term is not None
    assert course is not None
    assert room is not None

    programme = db_session.get(
        Programme, course.programme_id
    )

    faculty = Faculty(
        user_id=faculty_user.id,
        department_id=programme.department_id,
        employee_code=f"T-{uuid4().hex[:12]}",
        designation="Test Faculty",
        is_active=True,
    )

    db_session.add(faculty)
    db_session.flush()

    db_session.add(
        FacultyAssignment(
            faculty_id=faculty.id,
            course_id=course.id,
            academic_term_id=term.id,
            is_active=True,
        )
    )

    db_session.flush()

    student_ids = list(
        db_session.scalars(
            select(CourseEnrollment.student_id).where(
                CourseEnrollment.course_id == course.id,
                CourseEnrollment.academic_term_id == term.id,
                CourseEnrollment.status == "ENROLLED",
            )
        ).all()
    )

    assert len(student_ids) >= 2

    exam_date = term.end_date - timedelta(days=4)

    response = client.post(
        EXAMS,
        headers=exam_headers,
        json={
            "academic_term_id": term.id,
            "code": f"AS-{uuid4().hex[:10]}",
            "name": "Assessment Test Examination",
            "exam_type": "END_SEMESTER",
            "start_date": exam_date.isoformat(),
            "end_date": exam_date.isoformat(),
        },
    )

    assert response.status_code == 201, response.text

    exam_id = response.json()["id"]

    response = client.post(
        f"{EXAMS}/{exam_id}/schedules",
        headers=exam_headers,
        json={
            "course_id": course.id,
            "room_id": room.id,
            "exam_date": exam_date.isoformat(),
            "start_time": "09:00:00",
            "end_time": "11:00:00",
        },
    )

    assert response.status_code == 201, response.text

    response = client.post(
        f"{EXAMS}/{exam_id}/publish",
        headers=exam_headers,
    )

    assert response.status_code == 200, response.text

    return {
        "exam_headers": exam_headers,
        "faculty_headers": faculty_headers,
        "exam_id": exam_id,
        "course_id": course.id,
        "faculty_id": faculty.id,
        "student_ids": student_ids,
    }


@pytest.fixture
def component_payload(assessment_data):
    return {
        "examination_id": assessment_data["exam_id"],
        "course_id": assessment_data["course_id"],
        "code": "INTERNAL",
        "name": "Internal Assessment",
        "component_type": "INTERNAL",
        "maximum_marks": 40,
        "passing_marks": 16,
        "weightage": 40,
    }


@pytest.fixture
def component(
    client, assessment_data, component_payload
):
    response = client.post(
        COMPONENTS,
        headers=assessment_data["exam_headers"],
        json=component_payload,
    )

    assert response.status_code == 201, response.text

    return response.json()


@pytest.fixture
def marks_payload(assessment_data):
    return {
        "marks": [
            {
                "student_id": student_id,
                "marks_obtained": 30,
                "status": "PRESENT",
            }
            for student_id in assessment_data["student_ids"]
        ]
    }


def save_marks(client, data, component, payload):
    return client.post(
        f"{COMPONENTS}/{component['id']}/marks",
        headers=data["faculty_headers"],
        json=payload,
    )


@pytest.fixture
def saved_marks(
    client, assessment_data, component, marks_payload
):
    response = save_marks(
        client, assessment_data, component, marks_payload
    )

    assert response.status_code == 200, response.text

    return response.json()


@pytest.fixture
def submission(
    client, assessment_data, component, saved_marks
):
    response = client.post(
        f"{COMPONENTS}/{component['id']}/submit",
        headers=assessment_data["faculty_headers"],
    )

    assert response.status_code == 200, response.text

    return response.json()


@pytest.fixture
def approved_submission(
    client, assessment_data, submission
):
    response = client.post(
        f"{SUBMISSIONS}/{submission['id']}/approve",
        headers=assessment_data["exam_headers"],
        json={"remarks": "Verified marks."},
    )

    assert response.status_code == 200, response.text

    return response.json()


def test_create_component(component):
    assert component["code"] == "INTERNAL"
    assert float(component["maximum_marks"]) == 40


def test_faculty_create_component(
    client, assessment_data, component_payload
):
    response = client.post(
        COMPONENTS,
        headers=assessment_data["faculty_headers"],
        json=component_payload,
    )

    assert response.status_code == 201


def test_duplicate_component(
    client, assessment_data, component, component_payload
):
    response = client.post(
        COMPONENTS,
        headers=assessment_data["exam_headers"],
        json=component_payload,
    )

    assert response.status_code == 409


def test_invalid_passing_marks(
    client, assessment_data, component_payload
):
    component_payload["passing_marks"] = 50

    response = client.post(
        COMPONENTS,
        headers=assessment_data["exam_headers"],
        json=component_payload,
    )

    assert response.status_code == 422


def test_weightage_exceeds_100(
    client, assessment_data, component, component_payload
):
    component_payload.update({
        "code": "EXTERNAL",
        "component_type": "EXTERNAL",
        "weightage": 70,
    })

    response = client.post(
        COMPONENTS,
        headers=assessment_data["exam_headers"],
        json=component_payload,
    )

    assert response.status_code == 400


def test_weightage_exactly_100(
    client, assessment_data, component, component_payload
):
    component_payload.update({
        "code": "EXTERNAL",
        "component_type": "EXTERNAL",
        "weightage": 60,
    })

    response = client.post(
        COMPONENTS,
        headers=assessment_data["exam_headers"],
        json=component_payload,
    )

    assert response.status_code == 201


def test_list_components(
    client, assessment_data, component
):
    response = client.get(
        COMPONENTS,
        headers=assessment_data["faculty_headers"],
        params={
            "examination_id": assessment_data["exam_id"]
        },
    )

    assert response.status_code == 200

    assert component["id"] in [
        item["id"] for item in response.json()
    ]


def test_get_component(
    client, assessment_data, component
):
    response = client.get(
        f"{COMPONENTS}/{component['id']}",
        headers=assessment_data["faculty_headers"],
    )

    assert response.status_code == 200
    assert response.json()["id"] == component["id"]


def test_update_component(
    client, assessment_data, component, component_payload
):
    component_payload["name"] = "Updated Internal Assessment"

    response = client.patch(
        f"{COMPONENTS}/{component['id']}",
        headers=assessment_data["exam_headers"],
        json=component_payload,
    )

    assert response.status_code == 200
    assert response.json()["name"] == component_payload["name"]


def test_faculty_assignments(client, assessment_data):
    response = client.get(
        "/api/v1/faculty/assignments",
        headers=assessment_data["faculty_headers"],
    )

    assert response.status_code == 200

    assert assessment_data["course_id"] in [
        item["course_id"] for item in response.json()
    ]


def test_component_students(
    client, assessment_data, component
):
    response = client.get(
        f"{COMPONENTS}/{component['id']}/students",
        headers=assessment_data["faculty_headers"],
    )

    assert response.status_code == 200

    assert {
        item["student_id"] for item in response.json()
    } == set(assessment_data["student_ids"])


def test_bulk_marks_entry(
    saved_marks, assessment_data
):
    assert len(saved_marks) == len(
        assessment_data["student_ids"]
    )

    assert all(
        float(item["marks_obtained"]) == 30
        for item in saved_marks
    )


def test_marks_above_maximum(
    client, assessment_data, component, marks_payload
):
    marks_payload["marks"][0]["marks_obtained"] = 41

    response = save_marks(
        client, assessment_data, component, marks_payload
    )

    assert response.status_code == 400

    response = client.get(
        f"{COMPONENTS}/{component['id']}/marks",
        headers=assessment_data["faculty_headers"],
    )

    assert response.status_code == 200
    assert response.json() == []


def test_negative_marks(
    client, assessment_data, component, marks_payload
):
    marks_payload["marks"][0]["marks_obtained"] = -1

    response = save_marks(
        client, assessment_data, component, marks_payload
    )

    assert response.status_code == 422


def test_absent_student(
    client, assessment_data, component, marks_payload
):
    marks_payload["marks"][0].update({
        "status": "ABSENT",
        "marks_obtained": None,
    })

    response = save_marks(
        client, assessment_data, component, marks_payload
    )

    assert response.status_code == 200

    assert any(
        item["status"] == "ABSENT"
        and item["marks_obtained"] is None
        for item in response.json()
    )


def test_absent_student_with_marks(
    client, assessment_data, component, marks_payload
):
    marks_payload["marks"][0]["status"] = "ABSENT"

    response = save_marks(
        client, assessment_data, component, marks_payload
    )

    assert response.status_code == 422


def test_duplicate_student_marks(
    client, assessment_data, component, marks_payload
):
    marks_payload["marks"].append(
        marks_payload["marks"][0].copy()
    )

    response = save_marks(
        client, assessment_data, component, marks_payload
    )

    assert response.status_code == 422


def test_unenrolled_student(
    client, assessment_data, component, marks_payload
):
    marks_payload["marks"][0]["student_id"] = 2147483647

    response = save_marks(
        client, assessment_data, component, marks_payload
    )

    assert response.status_code == 400


def test_update_draft_marks(
    client,
    assessment_data,
    component,
    marks_payload,
    saved_marks,
):
    marks_payload["marks"][0]["marks_obtained"] = 35

    response = save_marks(
        client, assessment_data, component, marks_payload
    )

    assert response.status_code == 200

    student_id = marks_payload["marks"][0]["student_id"]

    updated = next(
        item for item in response.json()
        if item["student_id"] == student_id
    )

    assert float(updated["marks_obtained"]) == 35


def test_component_locked_after_marks_entry(
    client,
    assessment_data,
    component,
    component_payload,
    saved_marks,
):
    response = client.patch(
        f"{COMPONENTS}/{component['id']}",
        headers=assessment_data["exam_headers"],
        json=component_payload,
    )

    assert response.status_code == 409


def test_incomplete_marks_submission(
    client, assessment_data, component, marks_payload
):
    marks_payload["marks"] = marks_payload["marks"][:1]

    response = save_marks(
        client, assessment_data, component, marks_payload
    )

    assert response.status_code == 200

    response = client.post(
        f"{COMPONENTS}/{component['id']}/submit",
        headers=assessment_data["faculty_headers"],
    )

    assert response.status_code == 409


def test_submit_complete_marks(submission):
    assert submission["status"] == "SUBMITTED"
    assert submission["submitted_at"] is not None


def test_submitted_marks_locked(
    client,
    assessment_data,
    component,
    marks_payload,
    submission,
):
    response = save_marks(
        client, assessment_data, component, marks_payload
    )

    assert response.status_code == 409


def test_approve_submission(approved_submission):
    assert approved_submission["status"] == "APPROVED"
    assert approved_submission["reviewed_by"] is not None


def test_approved_marks_locked(
    client,
    assessment_data,
    component,
    marks_payload,
    approved_submission,
):
    response = save_marks(
        client, assessment_data, component, marks_payload
    )

    assert response.status_code == 409


def test_return_and_resubmit(
    client,
    assessment_data,
    component,
    marks_payload,
    submission,
):
    response = client.post(
        f"{SUBMISSIONS}/{submission['id']}/return",
        headers=assessment_data["exam_headers"],
        json={"remarks": "Verify student marks."},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "RETURNED"

    marks_payload["marks"][0]["marks_obtained"] = 32

    response = save_marks(
        client, assessment_data, component, marks_payload
    )

    assert response.status_code == 200

    response = client.post(
        f"{COMPONENTS}/{component['id']}/submit",
        headers=assessment_data["faculty_headers"],
    )

    assert response.status_code == 200
    assert response.json()["status"] == "SUBMITTED"
    assert response.json()["id"] == submission["id"]


def test_return_requires_remarks(
    client, assessment_data, submission
):
    response = client.post(
        f"{SUBMISSIONS}/{submission['id']}/return",
        headers=assessment_data["exam_headers"],
        json={},
    )

    assert response.status_code == 400


def test_faculty_cannot_approve(
    client, assessment_data, submission
):
    response = client.post(
        f"{SUBMISSIONS}/{submission['id']}/approve",
        headers=assessment_data["faculty_headers"],
        json={},
    )

    assert response.status_code == 403


def test_student_cannot_enter_marks(
    client,
    student_user,
    auth_headers,
    component,
    marks_payload,
):
    response = client.post(
        f"{COMPONENTS}/{component['id']}/marks",
        headers=auth_headers(student_user),
        json=marks_payload,
    )

    assert response.status_code == 403


def test_unassigned_faculty(
    client,
    db_session,
    user_factory,
    auth_headers,
    assessment_data,
    component,
    marks_payload,
):
    user = user_factory("FACULTY")

    course = db_session.get(
        Course, assessment_data["course_id"]
    )

    programme = db_session.get(
        Programme, course.programme_id
    )

    faculty = Faculty(
        user_id=user.id,
        department_id=programme.department_id,
        employee_code=f"T-{uuid4().hex[:12]}",
        designation="Unassigned Faculty",
        is_active=True,
    )

    db_session.add(faculty)
    db_session.flush()

    response = client.post(
        f"{COMPONENTS}/{component['id']}/marks",
        headers=auth_headers(user),
        json=marks_payload,
    )

    assert response.status_code == 403


def test_list_submissions(
    client, assessment_data, submission
):
    response = client.get(
        SUBMISSIONS,
        headers=assessment_data["exam_headers"],
        params={"status": "SUBMITTED"},
    )

    assert response.status_code == 200

    assert submission["id"] in [
        item["id"] for item in response.json()
    ]


def test_unauthenticated_assessment_access(client):
    response = client.get(COMPONENTS)

    assert response.status_code == 401


def test_marks_approval_audit(
    db_session, approved_submission
):
    audit = db_session.scalar(
        select(AuditLog).where(
            AuditLog.action == "MARKS_APPROVED",
            AuditLog.entity_id == approved_submission["id"],
        )
    )

    assert audit is not None