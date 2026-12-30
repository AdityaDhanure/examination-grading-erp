from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.session import engine, get_db
from app.main import app
from app.models.auth import Role, User
from app.security.password import hash_password


TEST_PASSWORD = "IntegrationTest@2027"


@pytest.fixture
def db_session():

    connection = engine.connect()
    transaction = connection.begin()

    session = Session(
        bind=connection,
        autoflush=False,
        expire_on_commit=False,
        join_transaction_mode="create_savepoint",
    )

    try:
        yield session

    finally:
        session.close()

        if transaction.is_active:
            transaction.rollback()

        connection.close()


@pytest.fixture
def client(db_session):

    def override_get_db():
        yield db_session

    previous_overrides = app.dependency_overrides.copy()

    app.dependency_overrides[get_db] = override_get_db

    try:

        with TestClient(app) as test_client:
            yield test_client

    finally:

        app.dependency_overrides.clear()

        app.dependency_overrides.update(
            previous_overrides
        )


@pytest.fixture
def test_password():

    return TEST_PASSWORD


@pytest.fixture
def user_factory(db_session):

    def create_user(
        role_code="STUDENT",
        is_active=True,
    ):

        role = db_session.scalar(
            select(Role).where(
                Role.code == role_code
            )
        )

        if role is None:
            raise RuntimeError(
                f"Required role not found: {role_code}"
            )

        user = User(
            full_name=f"Test {role_code}",
            email=f"test-{uuid4().hex}@example.com",
            password_hash=hash_password(TEST_PASSWORD),
            role_id=role.id,
            is_active=is_active,
        )

        db_session.add(user)
        db_session.flush()

        return user

    return create_user


@pytest.fixture
def admin_user(user_factory):

    return user_factory("ADMIN")


@pytest.fixture
def faculty_user(user_factory):

    return user_factory("FACULTY")


@pytest.fixture
def student_user(user_factory):

    return user_factory("STUDENT")


@pytest.fixture
def exam_cell_user(user_factory):

    return user_factory("EXAM_CELL")


@pytest.fixture
def auth_headers(client):

    def generate_headers(
        user,
        password=TEST_PASSWORD,
    ):

        response = client.post(
            "/api/v1/auth/login",
            json={
                "email": user.email,
                "password": password,
            },
        )

        assert response.status_code == 200, response.text

        token = response.json()["access_token"]

        return {
            "Authorization": f"Bearer {token}"
        }

    return generate_headers