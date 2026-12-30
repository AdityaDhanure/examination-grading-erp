from uuid import uuid4

import pytest
from sqlalchemy import select

from app.models.auth import AuditLog, User
from app.security.password import verify_password


USERS_URL = "/api/v1/users"
ROLES_URL = "/api/v1/roles"
LOGIN_URL = "/api/v1/auth/login"
PROFILE_URL = "/api/v1/auth/me"
PASSWORD_URL = "/api/v1/auth/change-password"

NEW_PASSWORD = "UpdatedIntegration@2027"


def new_user_payload(role="STUDENT"):

    return {
        "full_name": "Integration Test User",
        "email": f"test-{uuid4().hex}@example.com",
        "password": "IntegrationTest@2027",
        "role_code": role,
    }


def test_admin_list_users(
    client,
    admin_user,
    auth_headers,
):

    response = client.get(
        USERS_URL,
        headers=auth_headers(admin_user),
    )

    assert response.status_code == 200


def test_admin_list_roles(
    client,
    admin_user,
    auth_headers,
):

    response = client.get(
        ROLES_URL,
        headers=auth_headers(admin_user),
    )

    assert response.status_code == 200


def test_admin_create_user(
    client,
    db_session,
    admin_user,
    auth_headers,
):

    payload = new_user_payload()

    response = client.post(
        USERS_URL,
        headers=auth_headers(admin_user),
        json=payload,
    )

    assert response.status_code == 201

    data = response.json()

    assert data["email"] == payload["email"]
    assert data["role"]["code"] == "STUDENT"
    assert "password_hash" not in data

    user = db_session.get(User, data["id"])

    assert user.password_hash != payload["password"]

    assert verify_password(
        payload["password"],
        user.password_hash,
    )

    audit = db_session.scalar(
        select(AuditLog).where(
            AuditLog.action == "USER_CREATED",
            AuditLog.entity_id == user.id,
            AuditLog.user_id == admin_user.id,
        )
    )

    assert audit is not None


def test_duplicate_email(
    client,
    admin_user,
    student_user,
    auth_headers,
):

    payload = new_user_payload()
    payload["email"] = student_user.email

    response = client.post(
        USERS_URL,
        headers=auth_headers(admin_user),
        json=payload,
    )

    assert response.status_code == 409


def test_invalid_role(
    client,
    admin_user,
    auth_headers,
):

    response = client.post(
        USERS_URL,
        headers=auth_headers(admin_user),
        json=new_user_payload("INVALID_ROLE"),
    )

    assert response.status_code == 422


def test_admin_get_user(
    client,
    admin_user,
    student_user,
    auth_headers,
):

    response = client.get(
        f"{USERS_URL}/{student_user.id}",
        headers=auth_headers(admin_user),
    )

    assert response.status_code == 200

    assert response.json()["id"] == student_user.id


def test_user_not_found(
    client,
    admin_user,
    auth_headers,
):

    response = client.get(
        f"{USERS_URL}/2147483647",
        headers=auth_headers(admin_user),
    )

    assert response.status_code == 404


@pytest.mark.parametrize(
    "role_code",
    ["FACULTY", "STUDENT", "EXAM_CELL"],
)
def test_non_admin_cannot_list_users(
    client,
    user_factory,
    auth_headers,
    role_code,
):

    user = user_factory(role_code)

    response = client.get(
        USERS_URL,
        headers=auth_headers(user),
    )

    assert response.status_code == 403


@pytest.mark.parametrize(
    "role_code",
    ["FACULTY", "STUDENT", "EXAM_CELL"],
)
def test_non_admin_cannot_create_users(
    client,
    user_factory,
    auth_headers,
    role_code,
):

    user = user_factory(role_code)

    response = client.post(
        USERS_URL,
        headers=auth_headers(user),
        json=new_user_payload(),
    )

    assert response.status_code == 403


@pytest.mark.parametrize(
    "role_code",
    ["FACULTY", "STUDENT", "EXAM_CELL"],
)
def test_non_admin_cannot_list_roles(
    client,
    user_factory,
    auth_headers,
    role_code,
):

    user = user_factory(role_code)

    response = client.get(
        ROLES_URL,
        headers=auth_headers(user),
    )

    assert response.status_code == 403


def test_student_cannot_access_other_user(
    client,
    student_user,
    admin_user,
    auth_headers,
):

    response = client.get(
        f"{USERS_URL}/{admin_user.id}",
        headers=auth_headers(student_user),
    )

    assert response.status_code == 403


def test_student_cannot_update_status(
    client,
    student_user,
    admin_user,
    auth_headers,
):

    response = client.patch(
        f"{USERS_URL}/{admin_user.id}/status",
        headers=auth_headers(student_user),
        json={"is_active": False},
    )

    assert response.status_code == 403


def test_account_deactivation_and_reactivation(
    client,
    db_session,
    admin_user,
    student_user,
    auth_headers,
    test_password,
):

    admin_headers = auth_headers(admin_user)
    student_headers = auth_headers(student_user)

    url = f"{USERS_URL}/{student_user.id}/status"

    response = client.patch(
        url,
        headers=admin_headers,
        json={"is_active": False},
    )

    assert response.status_code == 200
    assert response.json()["is_active"] is False

    response = client.get(
        PROFILE_URL,
        headers=student_headers,
    )

    assert response.status_code == 401

    response = client.post(
        LOGIN_URL,
        json={
            "email": student_user.email,
            "password": test_password,
        },
    )

    assert response.status_code == 401

    response = client.patch(
        url,
        headers=admin_headers,
        json={"is_active": True},
    )

    assert response.status_code == 200
    assert response.json()["is_active"] is True

    response = client.post(
        LOGIN_URL,
        json={
            "email": student_user.email,
            "password": test_password,
        },
    )

    assert response.status_code == 200

    audits = db_session.scalars(
        select(AuditLog).where(
            AuditLog.action == "USER_STATUS_UPDATED",
            AuditLog.entity_id == student_user.id,
        )
    ).all()

    assert len(audits) == 2


def test_admin_cannot_deactivate_self(
    client,
    admin_user,
    auth_headers,
):

    response = client.patch(
        f"{USERS_URL}/{admin_user.id}/status",
        headers=auth_headers(admin_user),
        json={"is_active": False},
    )

    assert response.status_code == 400


def test_change_password(
    client,
    db_session,
    faculty_user,
    auth_headers,
    test_password,
):

    headers = auth_headers(faculty_user)

    response = client.post(
        PASSWORD_URL,
        headers=headers,
        json={
            "current_password": test_password,
            "new_password": NEW_PASSWORD,
        },
    )

    assert response.status_code == 200

    response = client.post(
        LOGIN_URL,
        json={
            "email": faculty_user.email,
            "password": test_password,
        },
    )

    assert response.status_code == 401

    response = client.post(
        LOGIN_URL,
        json={
            "email": faculty_user.email,
            "password": NEW_PASSWORD,
        },
    )

    assert response.status_code == 200

    audit = db_session.scalar(
        select(AuditLog).where(
            AuditLog.action == "PASSWORD_CHANGED",
            AuditLog.user_id == faculty_user.id,
        )
    )

    assert audit is not None


def test_change_password_wrong_current(
    client,
    faculty_user,
    auth_headers,
):

    response = client.post(
        PASSWORD_URL,
        headers=auth_headers(faculty_user),
        json={
            "current_password": "IncorrectPassword",
            "new_password": NEW_PASSWORD,
        },
    )

    assert response.status_code == 400


def test_change_password_same_password(
    client,
    faculty_user,
    auth_headers,
    test_password,
):

    response = client.post(
        PASSWORD_URL,
        headers=auth_headers(faculty_user),
        json={
            "current_password": test_password,
            "new_password": test_password,
        },
    )

    assert response.status_code == 400


def test_change_password_too_short(
    client,
    faculty_user,
    auth_headers,
    test_password,
):

    response = client.post(
        PASSWORD_URL,
        headers=auth_headers(faculty_user),
        json={
            "current_password": test_password,
            "new_password": "short",
        },
    )

    assert response.status_code == 422


def test_change_password_without_token(
    client,
    test_password,
):

    response = client.post(
        PASSWORD_URL,
        json={
            "current_password": test_password,
            "new_password": NEW_PASSWORD,
        },
    )

    assert response.status_code == 401