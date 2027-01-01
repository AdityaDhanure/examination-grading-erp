from datetime import datetime, timezone
from secrets import token_urlsafe

from sqlalchemy.orm import Session

from app.config.settings import settings
from app.repositories.auth import AuthRepository
from app.schemas.auth import (
    LoginRequest,
    LoginResponse,
    UserResponse,
)
from app.security.password import (
    hash_password,
    verify_password,
)
from app.security.tokens import create_access_token


class InvalidCredentialsError(Exception):
    """Raised when authentication fails."""


# Used to reduce timing differences when an email
# does not correspond to an existing account.
DUMMY_PASSWORD_HASH = hash_password(
    token_urlsafe(32)
)


class AuthService:

    def __init__(self, db: Session):

        self.db = db
        self.repository = AuthRepository(db)

    def login(
        self,
        request: LoginRequest,
    ) -> LoginResponse:

        email = request.email.strip().lower()
        password = request.password.get_secret_value()

        user = self.repository.get_user_by_email(
            email
        )

        stored_hash = (
            user.password_hash
            if user is not None
            else DUMMY_PASSWORD_HASH
        )

        password_valid = verify_password(
            password,
            stored_hash,
        )

        if (
            user is None
            or not password_valid
            or not user.is_active
        ):

            self.repository.create_audit_log(
                action="LOGIN_FAILED",
                user_id=user.id if user else None,
                entity_type="USER",
                entity_id=user.id if user else None,
                details={
                    "reason": "Authentication rejected"
                },
            )

            self.db.commit()

            raise InvalidCredentialsError(
                "Invalid email or password."
            )

        access_token = create_access_token(
            user_id=user.id
        , password_hash=user.password_hash)

        user.last_login_at = datetime.now(
            timezone.utc
        )

        self.repository.create_audit_log(
            action="LOGIN_SUCCESS",
            user_id=user.id,
            entity_type="USER",
            entity_id=user.id,
        )

        self.db.flush()

        response = LoginResponse(
            access_token=access_token,
            token_type="bearer",
            expires_in=(
                settings.ACCESS_TOKEN_EXPIRE_MINUTES
                * 60
            ),
            user=UserResponse.model_validate(user),
        )

        self.db.commit()

        return response