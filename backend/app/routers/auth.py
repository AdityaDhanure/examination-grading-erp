from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Response,
    status,
)
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.repositories.auth import AuthRepository
from app.schemas.auth import (
    LoginRequest,
    LoginResponse,
    RoleResponse,
    UserResponse,
)
from app.security.dependencies import (
    AdminUser,
    CurrentUser,
)
from app.services.auth import (
    AuthService,
    InvalidCredentialsError,
)


router = APIRouter(
    prefix="/api/v1",
    tags=["Authentication and Authorization"],
)


DatabaseSession = Annotated[
    Session,
    Depends(get_db),
]


@router.post(
    "/auth/login",
    response_model=LoginResponse,
)
def login(
    request: LoginRequest,
    response: Response,
    db: DatabaseSession,
):

    service = AuthService(db)

    try:

        result = service.login(request)

    except InvalidCredentialsError as exc:

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={
                "WWW-Authenticate": "Bearer"
            },
        ) from None

    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"

    return result


@router.get(
    "/auth/me",
    response_model=UserResponse,
)
def get_profile(
    current_user: CurrentUser,
):

    return current_user


@router.get(
    "/roles",
    response_model=list[RoleResponse],
)
def list_roles(
    current_user: AdminUser,
    db: DatabaseSession,
):

    repository = AuthRepository(db)

    return repository.list_roles()


@router.get(
    "/users",
    response_model=list[UserResponse],
)
def list_users(
    current_user: AdminUser,
    db: DatabaseSession,
):

    repository = AuthRepository(db)

    return repository.list_users()