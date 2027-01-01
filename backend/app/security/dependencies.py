from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import (
    HTTPAuthorizationCredentials,
    HTTPBearer,
)
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.auth import User
from app.repositories.auth import AuthRepository
from app.security.roles import RoleCode
from app.security.tokens import (
    TokenValidationError,
    decode_access_token,
    token_matches_password,
)


bearer_scheme = HTTPBearer(
    auto_error=False,
    scheme_name="JWTBearer",
    bearerFormat="JWT",
)


def unauthorized_exception() -> HTTPException:

    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired authentication token.",
        headers={
            "WWW-Authenticate": "Bearer"
        },
    )


def get_current_user(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer_scheme),
    ],
    db: Annotated[
        Session,
        Depends(get_db),
    ],
) -> User:

    if credentials is None:
        raise unauthorized_exception()

    try:

        payload = decode_access_token(
            credentials.credentials
        )

        user_id = int(payload["sub"])

        if user_id <= 0:
            raise ValueError("Invalid user ID")

    except (
        TokenValidationError,
        ValueError,
        TypeError,
        KeyError,
    ):

        raise unauthorized_exception() from None

    repository = AuthRepository(db)

    user = repository.get_user_by_id(user_id)

    if user is None or not user.is_active:
        raise unauthorized_exception()

    if not token_matches_password(payload, user.password_hash):
        raise unauthorized_exception()

    return user


CurrentUser = Annotated[
    User,
    Depends(get_current_user),
]


def require_roles(*allowed_roles: RoleCode):

    allowed_codes = {
        role.value
        for role in allowed_roles
    }

    def check_role(
        current_user: CurrentUser,
    ) -> User:

        if current_user.role.code not in allowed_codes:

            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    "You do not have permission "
                    "to perform this operation."
                ),
            )

        return current_user

    return check_role


AdminUser = Annotated[
    User,
    Depends(require_roles(RoleCode.ADMIN)),
]