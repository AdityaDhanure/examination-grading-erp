from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.auth import (
    UserCreateRequest,
    UserStatusUpdateRequest,
    PasswordChangeRequest,
    UserResponse,
    MessageResponse,
)
from app.security.dependencies import (
    AdminUser,
    CurrentUser,
)
from app.services.users import (
    UserService,
    UserNotFoundError,
    DuplicateEmailError,
    InvalidRoleError,
    UserOperationError,
)


router = APIRouter(
    prefix="/api/v1",
    tags=["User Management"],
)


DatabaseSession = Annotated[
    Session,
    Depends(get_db),
]


@router.post(
    "/users",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_user(
    request: UserCreateRequest,
    current_user: AdminUser,
    db: DatabaseSession,
):

    service = UserService(db)

    try:

        return service.create_user(
            request,
            current_user,
        )

    except DuplicateEmailError as exc:

        raise HTTPException(
            status_code=409,
            detail=str(exc),
        ) from None

    except InvalidRoleError as exc:

        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from None


@router.get(
    "/users/{user_id}",
    response_model=UserResponse,
)
def get_user(
    user_id: int,
    current_user: AdminUser,
    db: DatabaseSession,
):

    service = UserService(db)

    try:

        return service.get_user(user_id)

    except UserNotFoundError as exc:

        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from None


@router.patch(
    "/users/{user_id}/status",
    response_model=UserResponse,
)
def update_user_status(
    user_id: int,
    request: UserStatusUpdateRequest,
    current_user: AdminUser,
    db: DatabaseSession,
):

    service = UserService(db)

    try:

        return service.update_status(
            user_id,
            request,
            current_user,
        )

    except UserNotFoundError as exc:

        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from None

    except UserOperationError as exc:

        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from None


@router.post(
    "/auth/change-password",
    response_model=MessageResponse,
)
def change_password(
    request: PasswordChangeRequest,
    current_user: CurrentUser,
    db: DatabaseSession,
):

    service = UserService(db)

    try:

        service.change_password(
            current_user,
            request,
        )

    except UserOperationError as exc:

        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from None

    return MessageResponse(
        message="Password changed successfully."
    )