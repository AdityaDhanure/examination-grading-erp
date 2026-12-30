from datetime import timedelta
from uuid import uuid4

import pytest
from sqlalchemy import select

from app.models.academic import (
    AcademicTerm,
    Course,
    Student,
    CourseEnrollment,
)
from app.models.examination import ExaminationRoom
from app.models.auth import AuditLog


EXAMS = "/api/v1/examinations"
ROOMS = "/api/v1/examination-rooms"
STUDENT_SCHEDULES = "/api/v1/student/examination-schedules"


@pytest.fixture
def academic_data(db_session):

    term = db_session.scalar(
        select(AcademicTerm).where(
            AcademicTerm.academic_year == "2026-2027",
            AcademicTerm.term_number == 1,
        )
    )

    courses = db_session.scalars(
        select(Course).where(
            Course.code.in_([
                "COCE5011T",
                "COCE5012S",
                "SE101",
                "CND101",
            ])
        ).order_by(Course.id)
    ).all()

    rooms = db_session.scalars(
        select(ExaminationRoom).where(
            ExaminationRoom.room_code.in_([
                "R101", "R102", "R103"
            ])
        ).order_by(ExaminationRoom.id)
    ).all()

    assert term is not None
    assert len(courses) == 4
    assert len(rooms) == 3

    return {
        "term": term,
        "courses": courses,
        "rooms": rooms,
        "exam_date": term.end_date - timedelta(days=10),
    }


@pytest.fixture
def exam_headers(exam_cell_user, auth_headers):
    return auth_headers(exam_cell_user)


@pytest.fixture
def exam_payload(academic_data):

    exam_date = academic_data["exam_date"]

    return {
        "academic_term_id": academic_data["term"].id,
        "code": f"TEST-{uuid4().hex[:10]}",
        "name": "Test End Semester Examination",
        "exam_type": "END_SEMESTER",
        "start_date": exam_date.isoformat(),
        "end_date": (
            exam_date + timedelta(days=5)
        ).isoformat(),
    }


@pytest.fixture
def examination(client, exam_headers, exam_payload):

    response = client.post(
        EXAMS,
        headers=exam_headers,
        json=exam_payload,
    )

    assert response.status_code == 201, response.text

    return response.json()


@pytest.fixture
def schedule_payload(academic_data):

    return {
        "course_id": academic_data["courses"][0].id,
        "room_id": academic_data["rooms"][0].id,
        "exam_date": academic_data["exam_date"].isoformat(),
        "start_time": "09:00:00",
        "end_time": "11:00:00",
    }


@pytest.fixture
def scheduled_exam(
    client,
    examination,
    exam_headers,
    schedule_payload,
):

    response = client.post(
        f"{EXAMS}/{examination['id']}/schedules",
        headers=exam_headers,
        json=schedule_payload,
    )

    assert response.status_code == 201, response.text

    return response.json()


def test_create_examination(examination):
    assert examination["status"] == "DRAFT"


def test_list_examinations(
    client, examination, exam_headers
):
    response = client.get(EXAMS, headers=exam_headers)

    assert response.status_code == 200

    assert examination["id"] in [
        item["id"] for item in response.json()
    ]


def test_duplicate_examination(
    client, examination, exam_headers, exam_payload
):
    response = client.post(
        EXAMS,
        headers=exam_headers,
        json=exam_payload,
    )

    assert response.status_code == 409


def test_invalid_term(
    client, exam_headers, exam_payload
):
    exam_payload["academic_term_id"] = 2147483647

    response = client.post(
        EXAMS,
        headers=exam_headers,
        json=exam_payload,
    )

    assert response.status_code == 400


def test_examination_outside_term(
    client, exam_headers, exam_payload, academic_data
):
    exam_payload["end_date"] = (
        academic_data["term"].end_date
        + timedelta(days=1)
    ).isoformat()

    response = client.post(
        EXAMS,
        headers=exam_headers,
        json=exam_payload,
    )

    assert response.status_code == 400


def test_create_room(client, exam_headers):

    response = client.post(
        ROOMS,
        headers=exam_headers,
        json={
            "room_code": f"T-{uuid4().hex[:8]}",
            "building": "Test Building",
            "capacity": 50,
        },
    )

    assert response.status_code == 201


def test_duplicate_room(
    client, exam_headers, academic_data
):
    response = client.post(
        ROOMS,
        headers=exam_headers,
        json={
            "room_code": (
                academic_data["rooms"][0].room_code
            ),
            "building": "Test Building",
            "capacity": 50,
        },
    )

    assert response.status_code == 409


def test_create_schedule(scheduled_exam):
    assert scheduled_exam["status"] == "SCHEDULED"


def test_duplicate_course_schedule(
    client,
    examination,
    scheduled_exam,
    exam_headers,
    schedule_payload,
):
    response = client.post(
        f"{EXAMS}/{examination['id']}/schedules",
        headers=exam_headers,
        json=schedule_payload,
    )

    assert response.status_code == 409


def test_invalid_schedule_time(
    client,
    examination,
    exam_headers,
    schedule_payload,
):
    schedule_payload["end_time"] = "08:00:00"

    response = client.post(
        f"{EXAMS}/{examination['id']}/schedules",
        headers=exam_headers,
        json=schedule_payload,
    )

    assert response.status_code == 422


def test_schedule_outside_exam_dates(
    client,
    examination,
    exam_headers,
    schedule_payload,
    academic_data,
):
    schedule_payload["exam_date"] = (
        academic_data["exam_date"]
        - timedelta(days=1)
    ).isoformat()

    response = client.post(
        f"{EXAMS}/{examination['id']}/schedules",
        headers=exam_headers,
        json=schedule_payload,
    )

    assert response.status_code == 400


def test_insufficient_room_capacity(
    client,
    examination,
    exam_headers,
    schedule_payload,
    db_session,
):
    room = ExaminationRoom(
        room_code=f"T-{uuid4().hex[:8]}",
        building="Test Building",
        capacity=1,
        is_active=True,
    )

    db_session.add(room)
    db_session.flush()

    schedule_payload["room_id"] = room.id

    response = client.post(
        f"{EXAMS}/{examination['id']}/schedules",
        headers=exam_headers,
        json=schedule_payload,
    )

    assert response.status_code == 400

    assert "capacity" in response.json()["detail"].lower()


def test_room_conflict(
    client,
    examination,
    scheduled_exam,
    exam_headers,
    schedule_payload,
    academic_data,
):
    schedule_payload["course_id"] = (
        academic_data["courses"][1].id
    )

    response = client.post(
        f"{EXAMS}/{examination['id']}/schedules",
        headers=exam_headers,
        json=schedule_payload,
    )

    assert response.status_code == 409
    assert "room" in response.json()["detail"].lower()


def test_student_timetable_conflict(
    client,
    examination,
    scheduled_exam,
    exam_headers,
    schedule_payload,
    academic_data,
):
    schedule_payload["course_id"] = (
        academic_data["courses"][1].id
    )

    schedule_payload["room_id"] = (
        academic_data["rooms"][1].id
    )

    response = client.post(
        f"{EXAMS}/{examination['id']}/schedules",
        headers=exam_headers,
        json=schedule_payload,
    )

    assert response.status_code == 409

    assert "student" in response.json()["detail"].lower()


def test_non_overlapping_schedule(
    client,
    examination,
    scheduled_exam,
    exam_headers,
    schedule_payload,
    academic_data,
):
    schedule_payload["course_id"] = (
        academic_data["courses"][1].id
    )

    schedule_payload["start_time"] = "11:00:00"
    schedule_payload["end_time"] = "13:00:00"

    response = client.post(
        f"{EXAMS}/{examination['id']}/schedules",
        headers=exam_headers,
        json=schedule_payload,
    )

    assert response.status_code == 201


def test_update_schedule(
    client,
    scheduled_exam,
    exam_headers,
    schedule_payload,
):
    payload = {
        key: value
        for key, value in schedule_payload.items()
        if key != "course_id"
    }

    payload["start_time"] = "14:00:00"
    payload["end_time"] = "16:00:00"

    response = client.patch(
        f"/api/v1/examination-schedules/"
        f"{scheduled_exam['id']}",
        headers=exam_headers,
        json=payload,
    )

    assert response.status_code == 200
    assert response.json()["start_time"] == "14:00:00"


def test_publish_examination(
    client,
    examination,
    scheduled_exam,
    exam_headers,
    db_session,
):
    response = client.post(
        f"{EXAMS}/{examination['id']}/publish",
        headers=exam_headers,
    )

    assert response.status_code == 200
    assert response.json()["status"] == "PUBLISHED"

    audit = db_session.scalar(
        select(AuditLog).where(
            AuditLog.action == "EXAMINATION_PUBLISHED",
            AuditLog.entity_id == examination["id"],
        )
    )

    assert audit is not None


def test_publish_without_schedule(
    client, examination, exam_headers
):
    response = client.post(
        f"{EXAMS}/{examination['id']}/publish",
        headers=exam_headers,
    )

    assert response.status_code == 409


def test_published_schedule_cannot_be_modified(
    client,
    examination,
    scheduled_exam,
    exam_headers,
    schedule_payload,
):
    response = client.post(
        f"{EXAMS}/{examination['id']}/publish",
        headers=exam_headers,
    )

    assert response.status_code == 200

    payload = {
        key: value
        for key, value in schedule_payload.items()
        if key != "course_id"
    }

    response = client.patch(
        f"/api/v1/examination-schedules/"
        f"{scheduled_exam['id']}",
        headers=exam_headers,
        json=payload,
    )

    assert response.status_code == 409


@pytest.mark.parametrize(
    "role_code",
    ["FACULTY", "STUDENT"],
)
def test_unauthorized_examination_creation(
    client,
    user_factory,
    auth_headers,
    exam_payload,
    role_code,
):
    user = user_factory(role_code)

    response = client.post(
        EXAMS,
        headers=auth_headers(user),
        json=exam_payload,
    )

    assert response.status_code == 403


def test_examination_without_token(client):

    response = client.get(EXAMS)

    assert response.status_code == 401


def test_student_published_timetable(
    client,
    db_session,
    student_user,
    auth_headers,
    academic_data,
    examination,
    scheduled_exam,
    exam_headers,
):
    course = academic_data["courses"][0]

    student = Student(
        user_id=student_user.id,
        programme_id=course.programme_id,
        registration_number=f"T-{uuid4().hex[:12]}",
        roll_number="TEST",
        admission_year=2026,
        current_semester=1,
        is_active=True,
    )

    db_session.add(student)
    db_session.flush()

    db_session.add(
        CourseEnrollment(
            student_id=student.id,
            course_id=course.id,
            academic_term_id=academic_data["term"].id,
            status="ENROLLED",
        )
    )

    db_session.flush()

    headers = auth_headers(student_user)

    response = client.get(
        STUDENT_SCHEDULES,
        headers=headers,
    )

    assert response.status_code == 200

    assert scheduled_exam["id"] not in [
        item["id"] for item in response.json()
    ]

    response = client.post(
        f"{EXAMS}/{examination['id']}/publish",
        headers=exam_headers,
    )

    assert response.status_code == 200

    response = client.get(
        STUDENT_SCHEDULES,
        headers=headers,
    )

    assert response.status_code == 200

    assert scheduled_exam["id"] in [
        item["id"] for item in response.json()
    ]