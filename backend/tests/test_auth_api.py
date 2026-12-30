from uuid import uuid4

import pytest
from sqlalchemy import select

from app.models.auth import AuditLog, User


LOGIN_URL = "/api/v1/auth/login"
PROFILE_URL = "/api/v1/auth/me"


def test_successful_login(
    client,
    admin_user,
    test_password,
):

    response = client.post(
        LOGIN_URL,
        json={
            "email": admin_user.email,
            "password": test_password,
        },
    )

    assert response.status_code == 200
    assert response.json()["access_token"]


def test_incorrect_password(
    client,
    admin_user,
):

    response = client.post(
        LOGIN_URL,
        json={
            "email": admin_user.email,
            "password": "IncorrectPassword",
        },
    )

    assert response.status_code == 401


def test_nonexistent_user(
    client,
    test_password,
):

    response = client.post(
        LOGIN_URL,
        json={
            "email": f"{uuid4().hex}@example.com",
            "password": test_password,
        },
    )

    assert response.status_code == 401


def test_inactive_user_login(
    client,
    user_factory,
    test_password,
):

    user = user_factory(
        "STUDENT",
        is_active=False,
    )

    response = client.post(
        LOGIN_URL,
        json={
            "email": user.email,
            "password": test_password,
        },
    )

    assert response.status_code == 401


def test_email_normalization(
    client,
    admin_user,
    test_password,
):

    response = client.post(
        LOGIN_URL,
        json={
            "email": admin_user.email.upper(),
            "password": test_password,
        },
    )

    assert response.status_code == 200


def test_invalid_email(
    client,
    test_password,
):

    response = client.post(
        LOGIN_URL,
        json={
            "email": "invalid-email",
            "password": test_password,
        },
    )

    assert response.status_code == 422


def test_missing_password(
    client,
    admin_user,
):

    response = client.post(
        LOGIN_URL,
        json={
            "email": admin_user.email,
        },
    )

    assert response.status_code == 422


def test_profile_without_token(client):

    response = client.get(PROFILE_URL)

    assert response.status_code == 401


def test_profile_invalid_token(client):

    response = client.get(
        PROFILE_URL,
        headers={
            "Authorization": "Bearer invalid-token"
        },
    )

    assert response.status_code == 401


def test_authenticated_profile(
    client,
    admin_user,
    auth_headers,
):

    response = client.get(
        PROFILE_URL,
        headers=auth_headers(admin_user),
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == admin_user.id
    assert data["role"]["code"] == "ADMIN"

    assert "password" not in data
    assert "password_hash" not in data


@pytest.mark.parametrize(
    "role_code",
    [
        "ADMIN",
        "EXAM_CELL",
        "FACULTY",
        "STUDENT",
    ],
)
def test_login_for_each_role(
    client,
    user_factory,
    auth_headers,
    role_code,
):

    user = user_factory(role_code)

    response = client.get(
        PROFILE_URL,
        headers=auth_headers(user),
    )

    assert response.status_code == 200

    assert (
        response.json()["role"]["code"]
        == role_code
    )


def test_last_login_updated(
    db_session,
    admin_user,
    auth_headers,
):

    assert admin_user.last_login_at is None

    auth_headers(admin_user)

    db_session.expire_all()

    user = db_session.get(
        User,
        admin_user.id,
    )

    assert user.last_login_at is not None


def test_successful_login_audit(
    db_session,
    admin_user,
    auth_headers,
):

    auth_headers(admin_user)

    audit = db_session.scalar(
        select(AuditLog).where(
            AuditLog.user_id == admin_user.id,
            AuditLog.action == "LOGIN_SUCCESS",
        )
    )

    assert audit is not None


def test_failed_login_audit(
    client,
    db_session,
    admin_user,
):

    response = client.post(
        LOGIN_URL,
        json={
            "email": admin_user.email,
            "password": "IncorrectPassword",
        },
    )

    assert response.status_code == 401

    audit = db_session.scalar(
        select(AuditLog).where(
            AuditLog.user_id == admin_user.id,
            AuditLog.action == "LOGIN_FAILED",
        )
    )

    assert audit is not None