from uuid import uuid4

import pytest

from sqlalchemy import select

from app.models.academic import Student, Course
from app.models.auth import AuditLog

from tests.test_assessment_api import (
    assessment_data,
    component_payload,
    component,
    marks_payload,
    saved_marks,
    submission,
    approved_submission,
)


SCHEMES = "/api/v1/grading-schemes"
RESULTS = "/api/v1/results"
COMPONENTS = "/api/v1/assessment-components"
SUBMISSIONS = "/api/v1/marks-submissions"


@pytest.fixture
def scheme_payload(db_session, assessment_data):

    course = db_session.get(
        Course, assessment_data["course_id"]
    )

    ranges = [
        ("F", 0, 40, 0, False),
        ("P", 40, 50, 4, True),
        ("C", 50, 55, 5, True),
        ("B", 55, 60, 6, True),
        ("B+", 60, 70, 7, True),
        ("A", 70, 80, 8, True),
        ("A+", 80, 90, 9, True),
        ("O", 90, 100, 10, True),
    ]

    return {
        "programme_id": course.programme_id,
        "code": f"GS-{uuid4().hex[:10]}",
        "name": "Demonstration Grading Scheme",
        "maximum_grade_point": 10,
        "bands": [
            {
                "letter_grade": letter,
                "minimum_percentage": minimum,
                "maximum_percentage": maximum,
                "grade_point": point,
                "is_passing": passing,
            }
            for letter, minimum, maximum, point, passing
            in ranges
        ],
    }


@pytest.fixture
def scheme(client, assessment_data, scheme_payload):

    response = client.post(
        SCHEMES,
        headers=assessment_data["exam_headers"],
        json=scheme_payload,
    )

    assert response.status_code == 201, response.text

    return response.json()


@pytest.fixture
def complete_assessment(
    client,
    assessment_data,
    component_payload,
    approved_submission,
):

    payload = component_payload.copy()

    payload.update({
        "code": "EXTERNAL",
        "name": "External Examination",
        "component_type": "EXTERNAL",
        "maximum_marks": 60,
        "passing_marks": 24,
        "weightage": 60,
    })

    response = client.post(
        COMPONENTS,
        headers=assessment_data["exam_headers"],
        json=payload,
    )

    assert response.status_code == 201, response.text

    component_id = response.json()["id"]

    response = client.post(
        f"{COMPONENTS}/{component_id}/marks",
        headers=assessment_data["faculty_headers"],
        json={
            "marks": [
                {
                    "student_id": student_id,
                    "marks_obtained": 50,
                    "status": "PRESENT",
                }
                for student_id in assessment_data["student_ids"]
            ]
        },
    )

    assert response.status_code == 200, response.text

    response = client.post(
        f"{COMPONENTS}/{component_id}/submit",
        headers=assessment_data["faculty_headers"],
    )

    assert response.status_code == 200, response.text

    submission_id = response.json()["id"]

    response = client.post(
        f"{SUBMISSIONS}/{submission_id}/approve",
        headers=assessment_data["exam_headers"],
        json={"remarks": "External marks verified."},
    )

    assert response.status_code == 200, response.text

    return response.json()


@pytest.fixture
def calculation_payload(assessment_data, scheme):

    return {
        "student_id": assessment_data["student_ids"][0],
        "examination_id": assessment_data["exam_id"],
        "grading_scheme_id": scheme["id"],
    }


def calculate(client, data, payload):

    return client.post(
        f"{RESULTS}/calculate",
        headers=data["exam_headers"],
        json=payload,
    )


@pytest.fixture
def calculated_result(
    client,
    assessment_data,
    calculation_payload,
    complete_assessment,
):

    response = calculate(
        client, assessment_data, calculation_payload
    )

    assert response.status_code == 200, response.text

    return response.json()


@pytest.fixture
def submitted_result(
    client, assessment_data, calculated_result
):

    response = client.post(
        f"{RESULTS}/{calculated_result['id']}/submit",
        headers=assessment_data["exam_headers"],
    )

    assert response.status_code == 200, response.text

    return response.json()


@pytest.fixture
def approved_result(
    client, assessment_data, submitted_result
):

    response = client.post(
        f"{RESULTS}/{submitted_result['id']}/approve",
        headers=assessment_data["exam_headers"],
        json={"remarks": "Result verified."},
    )

    assert response.status_code == 200, response.text

    return response.json()


@pytest.fixture
def published_result(
    client, assessment_data, approved_result
):

    response = client.post(
        f"{RESULTS}/{approved_result['id']}/publish",
        headers=assessment_data["exam_headers"],
    )

    assert response.status_code == 200, response.text

    return response.json()


def test_create_scheme(scheme):

    assert len(scheme["bands"]) == 8
    assert float(scheme["maximum_grade_point"]) == 10


def test_duplicate_scheme(
    client, assessment_data, scheme, scheme_payload
):

    response = client.post(
        SCHEMES,
        headers=assessment_data["exam_headers"],
        json=scheme_payload,
    )

    assert response.status_code == 409


def test_grade_band_gap(
    client, assessment_data, scheme_payload
):

    scheme_payload["bands"][1]["minimum_percentage"] = 41

    response = client.post(
        SCHEMES,
        headers=assessment_data["exam_headers"],
        json=scheme_payload,
    )

    assert response.status_code == 400


def test_grade_band_overlap(
    client, assessment_data, scheme_payload
):

    scheme_payload["bands"][1]["minimum_percentage"] = 39

    response = client.post(
        SCHEMES,
        headers=assessment_data["exam_headers"],
        json=scheme_payload,
    )

    assert response.status_code == 400


def test_grade_point_above_maximum(
    client, assessment_data, scheme_payload
):

    scheme_payload["bands"][-1]["grade_point"] = 11

    response = client.post(
        SCHEMES,
        headers=assessment_data["exam_headers"],
        json=scheme_payload,
    )

    assert response.status_code == 400


def test_list_schemes(client, assessment_data, scheme):

    response = client.get(
        SCHEMES,
        headers=assessment_data["exam_headers"],
    )

    assert response.status_code == 200

    assert scheme["id"] in [
        item["id"] for item in response.json()
    ]


def test_scheme_details(client, assessment_data, scheme):

    response = client.get(
        f"{SCHEMES}/{scheme['id']}",
        headers=assessment_data["exam_headers"],
    )

    assert response.status_code == 200
    assert len(response.json()["bands"]) == 8


def test_calculate_result(calculated_result):

    assert calculated_result["status"] == "DRAFT"
    assert calculated_result["outcome"] == "PASS"
    assert float(calculated_result["sgpa"]) == 9

    assert len(calculated_result["courses"]) == 1

    course = calculated_result["courses"][0]

    assert float(course["percentage"]) == 80
    assert course["letter_grade"] == "A+"


def test_incomplete_weightage(
    client,
    assessment_data,
    calculation_payload,
    approved_submission,
):

    response = calculate(
        client, assessment_data, calculation_payload
    )

    assert response.status_code == 409


def test_missing_components(
    client, assessment_data, calculation_payload
):

    response = calculate(
        client, assessment_data, calculation_payload
    )

    assert response.status_code == 409


def test_recalculate_draft(
    client,
    assessment_data,
    calculation_payload,
    calculated_result,
):

    response = calculate(
        client, assessment_data, calculation_payload
    )

    assert response.status_code == 200

    assert (
        response.json()["id"]
        == calculated_result["id"]
    )


def test_list_results(
    client, assessment_data, calculated_result
):

    response = client.get(
        RESULTS,
        headers=assessment_data["exam_headers"],
        params={
            "examination_id": assessment_data["exam_id"]
        },
    )

    assert response.status_code == 200

    assert calculated_result["id"] in [
        item["id"] for item in response.json()
    ]


def test_result_details(
    client, assessment_data, calculated_result
):

    response = client.get(
        f"{RESULTS}/{calculated_result['id']}",
        headers=assessment_data["exam_headers"],
    )

    assert response.status_code == 200
    assert len(response.json()["courses"]) == 1


def test_submit_result(submitted_result):

    assert submitted_result["status"] == "UNDER_REVIEW"


def test_approve_result(approved_result):

    assert approved_result["status"] == "APPROVED"
    assert approved_result["approved_by"] is not None


def test_publish_result(published_result):

    assert published_result["status"] == "PUBLISHED"
    assert published_result["published_at"] is not None


def test_publish_before_approval(
    client, assessment_data, calculated_result
):

    response = client.post(
        f"{RESULTS}/{calculated_result['id']}/publish",
        headers=assessment_data["exam_headers"],
    )

    assert response.status_code == 409


def test_approve_draft(
    client, assessment_data, calculated_result
):

    response = client.post(
        f"{RESULTS}/{calculated_result['id']}/approve",
        headers=assessment_data["exam_headers"],
        json={},
    )

    assert response.status_code == 409


def test_return_and_recalculate(
    client,
    assessment_data,
    calculation_payload,
    submitted_result,
):

    response = client.post(
        f"{RESULTS}/{submitted_result['id']}/return",
        headers=assessment_data["exam_headers"],
        json={"remarks": "Verify result calculation."},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "RETURNED"

    response = calculate(
        client, assessment_data, calculation_payload
    )

    assert response.status_code == 200
    assert response.json()["status"] == "DRAFT"


def test_return_requires_remarks(
    client, assessment_data, submitted_result
):

    response = client.post(
        f"{RESULTS}/{submitted_result['id']}/return",
        headers=assessment_data["exam_headers"],
        json={},
    )

    assert response.status_code == 400


def test_published_result_locked(
    client,
    assessment_data,
    calculation_payload,
    published_result,
):

    response = calculate(
        client, assessment_data, calculation_payload
    )

    assert response.status_code == 409


def test_faculty_cannot_calculate(
    client, assessment_data, calculation_payload
):

    response = client.post(
        f"{RESULTS}/calculate",
        headers=assessment_data["faculty_headers"],
        json=calculation_payload,
    )

    assert response.status_code == 403


def test_student_cannot_create_scheme(
    client, student_user, auth_headers, scheme_payload
):

    response = client.post(
        SCHEMES,
        headers=auth_headers(student_user),
        json=scheme_payload,
    )

    assert response.status_code == 403


def test_unauthenticated_results(client):

    response = client.get(RESULTS)

    assert response.status_code == 401


def test_student_cannot_access_other_result(
    client,
    db_session,
    student_user,
    auth_headers,
    published_result,
    assessment_data,
):

    course = db_session.get(
        Course, assessment_data["course_id"]
    )

    student = Student(
        user_id=student_user.id,
        programme_id=course.programme_id,
        registration_number=f"T-{uuid4().hex[:12]}",
        roll_number="OTHER",
        admission_year=2026,
        current_semester=1,
        is_active=True,
    )

    db_session.add(student)
    db_session.flush()

    response = client.get(
        f"{RESULTS}/{published_result['id']}",
        headers=auth_headers(student_user),
    )

    assert response.status_code == 403


def test_student_published_result_access(
    client,
    db_session,
    student_user,
    auth_headers,
    published_result,
):

    student = db_session.get(
        Student, published_result["student_id"]
    )

    # Test-only mapping inside the rollback transaction.
    student.user_id = student_user.id
    db_session.flush()

    headers = auth_headers(student_user)

    response = client.get(
        f"{RESULTS}/{published_result['id']}",
        headers=headers,
    )

    assert response.status_code == 200

    response = client.get(
        "/api/v1/student/results",
        headers=headers,
    )

    assert response.status_code == 200

    assert published_result["id"] in [
        item["id"] for item in response.json()
    ]


def test_student_cannot_view_draft(
    client,
    db_session,
    student_user,
    auth_headers,
    calculated_result,
):

    student = db_session.get(
        Student, calculated_result["student_id"]
    )

    student.user_id = student_user.id
    db_session.flush()

    headers = auth_headers(student_user)

    response = client.get(
        f"{RESULTS}/{calculated_result['id']}",
        headers=headers,
    )

    assert response.status_code == 403

    response = client.get(
        "/api/v1/student/results",
        headers=headers,
    )

    assert response.status_code == 200
    records = response.json()

    # Existing published results are allowed.
    # The newly calculated draft must not be visible.
    assert all(
        record["id"] != calculated_result["id"]
        for record in records
    )

    assert all(
        record["status"] == "PUBLISHED"
        for record in records
    )

    assert all(
        record["student_id"] == student.id
        for record in records
    )


def test_result_publication_audit(
    db_session, published_result
):

    audit = db_session.scalar(
        select(AuditLog).where(
            AuditLog.action == "RESULT_PUBLISHED",
            AuditLog.entity_id == published_result["id"],
        )
    )

    assert audit is not None