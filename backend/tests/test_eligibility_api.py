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


RULES = "/api/v1/eligibility-rules"
EVALUATE = "/api/v1/eligibility/evaluate"
GENERATE = "/api/v1/hall-tickets/generate"
EXAMS = "/api/v1/examinations"
TICKETS = "/api/v1/hall-tickets"


@pytest.fixture
def eligibility_data(
    client,
    db_session,
    exam_cell_user,
    student_user,
    auth_headers,
):
    headers = auth_headers(exam_cell_user)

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
            ])
        ).order_by(Course.id)
    ).all()

    room = db_session.scalar(
        select(ExaminationRoom).where(
            ExaminationRoom.room_code == "R101"
        )
    )

    assert term is not None
    assert len(courses) == 2
    assert room is not None

    student = Student(
        user_id=student_user.id,
        programme_id=courses[0].programme_id,
        registration_number=f"T-{uuid4().hex[:12]}",
        roll_number="TEST",
        admission_year=2026,
        current_semester=1,
        is_active=True,
    )

    db_session.add(student)
    db_session.flush()

    for course in courses:
        db_session.add(
            CourseEnrollment(
                student_id=student.id,
                course_id=course.id,
                academic_term_id=term.id,
                status="ENROLLED",
            )
        )

    db_session.flush()

    from app.models.examination import ExaminationSchedule

    # Avoid conflicts with existing examination schedules.
    occupied_dates = set(
        db_session.scalars(
            select(ExaminationSchedule.exam_date).where(
                ExaminationSchedule.exam_date >= term.start_date,
                ExaminationSchedule.exam_date <= term.end_date,
            )
        ).all()
    )

    exam_date = term.end_date - timedelta(days=2)

    while exam_date >= term.start_date:

        if all(
            exam_date + timedelta(days=index)
            not in occupied_dates
            for index in range(3)
        ):
            break

        exam_date -= timedelta(days=1)

    assert exam_date >= term.start_date, (
        "No conflict-free examination period available."
    )

    response = client.post(
        EXAMS,
        headers=headers,
        json={
            "academic_term_id": term.id,
            "code": f"EL-{uuid4().hex[:10]}",
            "name": "Eligibility Test Examination",
            "exam_type": "END_SEMESTER",
            "start_date": exam_date.isoformat(),
            "end_date": (
                exam_date + timedelta(days=2)
            ).isoformat(),
        },
    )

    assert response.status_code == 201, response.text

    exam_id = response.json()["id"]
    schedules = []

    for index, course in enumerate(courses):

        response = client.post(
            f"{EXAMS}/{exam_id}/schedules",
            headers=headers,
            json={
                "course_id": course.id,
                "room_id": room.id,
                "exam_date": (
                    exam_date + timedelta(days=index)
                ).isoformat(),
                "start_time": "09:00:00",
                "end_time": "11:00:00",
            },
        )

        assert response.status_code == 201, response.text
        schedules.append(response.json()["id"])

    response = client.post(
        f"{EXAMS}/{exam_id}/publish",
        headers=headers,
    )

    assert response.status_code == 200, response.text

    return {
        "headers": headers,
        "student_headers": auth_headers(student_user),
        "student_id": student.id,
        "programme_id": student.programme_id,
        "exam_id": exam_id,
        "schedule_ids": schedules,
    }


@pytest.fixture
def rule_payload(eligibility_data):
    data = eligibility_data

    return {
        "examination_id": data["exam_id"],
        "programme_id": data["programme_id"],
        "minimum_attendance": 75,
        "require_fee_clearance": True,
        "require_registration": True,
        "is_active": True,
    }


@pytest.fixture
def rule(client, eligibility_data, rule_payload):
    response = client.post(
        RULES,
        headers=eligibility_data["headers"],
        json=rule_payload,
    )

    assert response.status_code == 201, response.text

    return response.json()


@pytest.fixture
def evaluation_payload(eligibility_data):
    data = eligibility_data

    return {
        "student_id": data["student_id"],
        "schedule_id": data["schedule_ids"][0],
        "attendance_percentage": 85,
        "fee_cleared": True,
        "registration_completed": True,
    }


def evaluate(client, data, payload):
    return client.post(
        EVALUATE,
        headers=data["headers"],
        json=payload,
    )


def generate(client, data):
    return client.post(
        GENERATE,
        headers=data["headers"],
        json={
            "student_id": data["student_id"],
            "examination_id": data["exam_id"],
        },
    )


@pytest.fixture
def issued_ticket(
    client,
    eligibility_data,
    rule,
    evaluation_payload,
):
    response = evaluate(
        client, eligibility_data, evaluation_payload
    )

    assert response.status_code == 200
    assert response.json()["status"] == "ELIGIBLE"

    response = generate(client, eligibility_data)

    assert response.status_code == 201, response.text

    return response.json()


def test_create_rule(rule):
    assert float(rule["minimum_attendance"]) == 75


def test_duplicate_rule(
    client, eligibility_data, rule, rule_payload
):
    response = client.post(
        RULES,
        headers=eligibility_data["headers"],
        json=rule_payload,
    )

    assert response.status_code == 409


def test_list_rules(client, eligibility_data, rule):
    response = client.get(
        RULES,
        headers=eligibility_data["headers"],
        params={
            "examination_id": eligibility_data["exam_id"]
        },
    )

    assert response.status_code == 200
    assert rule["id"] in [
        item["id"] for item in response.json()
    ]


def test_update_rule(
    client, eligibility_data, rule, rule_payload
):
    rule_payload["minimum_attendance"] = 80

    response = client.patch(
        f"{RULES}/{rule['id']}",
        headers=eligibility_data["headers"],
        json=rule_payload,
    )

    assert response.status_code == 200

    assert float(
        response.json()["minimum_attendance"]
    ) == 80


def test_invalid_attendance_rule(
    client, eligibility_data, rule_payload
):
    rule_payload["minimum_attendance"] = 101

    response = client.post(
        RULES,
        headers=eligibility_data["headers"],
        json=rule_payload,
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "attendance,fee,registered,expected",
    [
        (90, True, True, "ELIGIBLE"),
        (75, True, True, "ELIGIBLE"),
        (74, True, True, "INELIGIBLE"),
        (90, False, True, "INELIGIBLE"),
        (90, True, False, "INELIGIBLE"),
        (None, True, True, "INELIGIBLE"),
        (90, None, True, "INELIGIBLE"),
        (90, True, None, "INELIGIBLE"),
    ],
)
def test_eligibility_decision(
    client,
    eligibility_data,
    rule,
    evaluation_payload,
    attendance,
    fee,
    registered,
    expected,
):
    evaluation_payload.update({
        "attendance_percentage": attendance,
        "fee_cleared": fee,
        "registration_completed": registered,
    })

    response = evaluate(
        client,
        eligibility_data,
        evaluation_payload,
    )

    assert response.status_code == 200, response.text
    assert response.json()["status"] == expected


def test_evaluate_without_rule(
    client, eligibility_data, evaluation_payload
):
    response = evaluate(
        client,
        eligibility_data,
        evaluation_payload,
    )

    assert response.status_code == 409


def test_reevaluate_student(
    client, eligibility_data, rule, evaluation_payload
):
    evaluation_payload["attendance_percentage"] = 60

    first = evaluate(
        client, eligibility_data, evaluation_payload
    )

    assert first.status_code == 200
    assert first.json()["status"] == "INELIGIBLE"

    evaluation_payload["attendance_percentage"] = 85

    second = evaluate(
        client, eligibility_data, evaluation_payload
    )

    assert second.status_code == 200
    assert second.json()["status"] == "ELIGIBLE"
    assert first.json()["id"] == second.json()["id"]


def test_rule_locked_after_evaluation(
    client,
    eligibility_data,
    rule,
    rule_payload,
    evaluation_payload,
):
    response = evaluate(
        client, eligibility_data, evaluation_payload
    )

    assert response.status_code == 200

    response = client.patch(
        f"{RULES}/{rule['id']}",
        headers=eligibility_data["headers"],
        json=rule_payload,
    )

    assert response.status_code == 409


def test_generate_hall_ticket(issued_ticket):
    assert issued_ticket["status"] == "ISSUED"
    assert len(issued_ticket["items"]) == 1
    assert issued_ticket["ticket_number"].startswith("HT-")


def test_duplicate_hall_ticket(
    client, eligibility_data, issued_ticket
):
    response = generate(client, eligibility_data)

    assert response.status_code == 409


def test_no_eligible_examinations(
    client, eligibility_data, rule, evaluation_payload
):
    evaluation_payload["attendance_percentage"] = 50

    response = evaluate(
        client, eligibility_data, evaluation_payload
    )

    assert response.status_code == 200
    assert response.json()["status"] == "INELIGIBLE"

    response = generate(client, eligibility_data)

    assert response.status_code == 409


def test_partial_eligibility_ticket(
    client, eligibility_data, rule, evaluation_payload
):
    response = evaluate(
        client, eligibility_data, evaluation_payload
    )

    assert response.status_code == 200

    eligible_schedule = evaluation_payload["schedule_id"]

    evaluation_payload["schedule_id"] = (
        eligibility_data["schedule_ids"][1]
    )

    evaluation_payload["attendance_percentage"] = 60

    response = evaluate(
        client, eligibility_data, evaluation_payload
    )

    assert response.status_code == 200
    assert response.json()["status"] == "INELIGIBLE"

    response = generate(client, eligibility_data)

    assert response.status_code == 201

    items = response.json()["items"]

    assert len(items) == 1
    assert items[0]["schedule_id"] == eligible_schedule


def test_issued_ticket_blocks_reevaluation(
    client,
    eligibility_data,
    issued_ticket,
    evaluation_payload,
):
    response = evaluate(
        client, eligibility_data, evaluation_payload
    )

    assert response.status_code == 409


def test_revoke_and_reissue_ticket(
    client, eligibility_data, issued_ticket
):
    ticket_id = issued_ticket["id"]

    response = client.post(
        f"{TICKETS}/{ticket_id}/revoke",
        headers=eligibility_data["headers"],
    )

    assert response.status_code == 200
    assert response.json()["status"] == "REVOKED"

    response = generate(client, eligibility_data)

    assert response.status_code == 201
    assert response.json()["status"] == "ISSUED"
    assert response.json()["id"] == ticket_id

    assert (
        response.json()["ticket_number"]
        != issued_ticket["ticket_number"]
    )


def test_student_own_ticket(
    client, eligibility_data, issued_ticket
):
    response = client.get(
        f"{TICKETS}/{issued_ticket['id']}",
        headers=eligibility_data["student_headers"],
    )

    assert response.status_code == 200
    assert response.json()["id"] == issued_ticket["id"]


def test_student_cannot_access_other_ticket(
    client,
    db_session,
    user_factory,
    auth_headers,
    eligibility_data,
    issued_ticket,
):
    other_user = user_factory("STUDENT")

    other_student = Student(
        user_id=other_user.id,
        programme_id=eligibility_data["programme_id"],
        registration_number=f"T-{uuid4().hex[:12]}",
        roll_number="OTHER",
        admission_year=2026,
        current_semester=1,
        is_active=True,
    )

    db_session.add(other_student)
    db_session.flush()

    response = client.get(
        f"{TICKETS}/{issued_ticket['id']}",
        headers=auth_headers(other_user),
    )

    assert response.status_code == 403


def test_student_eligibility_list(
    client, eligibility_data, issued_ticket
):
    response = client.get(
        "/api/v1/student/eligibility",
        headers=eligibility_data["student_headers"],
    )

    assert response.status_code == 200

    assert len(response.json()) >= 1

    assert all(
        item["student_id"] == eligibility_data["student_id"]
        for item in response.json()
    )


def test_student_ticket_list(
    client, eligibility_data, issued_ticket
):
    response = client.get(
        "/api/v1/student/hall-tickets",
        headers=eligibility_data["student_headers"],
    )

    assert response.status_code == 200

    assert issued_ticket["id"] in [
        item["id"] for item in response.json()
    ]


def test_student_cannot_evaluate(
    client, eligibility_data, rule, evaluation_payload
):
    response = client.post(
        EVALUATE,
        headers=eligibility_data["student_headers"],
        json=evaluation_payload,
    )

    assert response.status_code == 403


def test_faculty_cannot_create_rule(
    client, faculty_user, auth_headers, rule_payload
):
    response = client.post(
        RULES,
        headers=auth_headers(faculty_user),
        json=rule_payload,
    )

    assert response.status_code == 403


def test_unauthenticated_ticket_access(client):
    response = client.get("/api/v1/student/hall-tickets")

    assert response.status_code == 401


def test_hall_ticket_audit(
    db_session, issued_ticket
):
    audit = db_session.scalar(
        select(AuditLog).where(
            AuditLog.action == "HALL_TICKET_ISSUED",
            AuditLog.entity_id == issued_ticket["id"],
        )
    )

    assert audit is not None