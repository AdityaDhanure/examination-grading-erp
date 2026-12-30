from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.auth import User
from app.repositories.auth import AuthRepository
from app.schemas.auth import (
    UserCreateRequest,
    UserStatusUpdateRequest,
    PasswordChangeRequest,
    UserResponse,
)
from app.security.password import (
    hash_password,
    verify_password,
)


class UserNotFoundError(Exception):
    pass


class DuplicateEmailError(Exception):
    pass


class InvalidRoleError(Exception):
    pass


class UserOperationError(Exception):
    pass


class UserService:

    def __init__(self, db: Session):

        self.db = db
        self.repository = AuthRepository(db)

    def create_user(
        self,
        request: UserCreateRequest,
        actor: User,
    ) -> UserResponse:

        email = request.email.strip().lower()

        existing_user = (
            self.repository.get_user_by_email(email)
        )

        if existing_user is not None:

            raise DuplicateEmailError(
                "A user with this email already exists."
            )

        # role_code = str(request.role_code)
        role_code = getattr(
            request.role_code,
            "value",
            request.role_code,
        )

        role = self.repository.get_role_by_code(
            role_code
        )

        if role is None:

            raise InvalidRoleError(
                "Requested role does not exist."
            )

        password_hash = hash_password(
            request.password.get_secret_value()
        )

        try:

            user = self.repository.create_user(
                full_name=request.full_name,
                email=email,
                password_hash=password_hash,
                role=role,
            )

            self.repository.create_audit_log(
                action="USER_CREATED",
                user_id=actor.id,
                entity_type="USER",
                entity_id=user.id,
                details={
                    "role": role.code,
                },
            )

            response = UserResponse.model_validate(
                user
            )

            self.db.commit()

            return response

        except IntegrityError:

            self.db.rollback()

            if self.repository.get_user_by_email(email):
                raise DuplicateEmailError(
                    "A user with this email already exists."
                ) from None

            raise

    def get_user(
        self,
        user_id: int,
    ) -> User:

        user = self.repository.get_user_by_id(
            user_id
        )

        if user is None:

            raise UserNotFoundError(
                "User not found."
            )

        return user

    def update_status(
        self,
        user_id: int,
        request: UserStatusUpdateRequest,
        actor: User,
    ) -> UserResponse:

        user = self.get_user(user_id)

        if (
            user.id == actor.id
            and not request.is_active
        ):

            raise UserOperationError(
                "You cannot deactivate your own account."
            )

        if user.is_active == request.is_active:

            return UserResponse.model_validate(user)

        previous_status = user.is_active

        user.is_active = request.is_active

        self.repository.create_audit_log(
            action="USER_STATUS_UPDATED",
            user_id=actor.id,
            entity_type="USER",
            entity_id=user.id,
            details={
                "previous_status": previous_status,
                "new_status": request.is_active,
            },
        )

        self.db.flush()

        response = UserResponse.model_validate(user)

        self.db.commit()

        return response

    def change_password(
        self,
        user: User,
        request: PasswordChangeRequest,
    ) -> None:

        current_password = (
            request.current_password.get_secret_value()
        )

        new_password = (
            request.new_password.get_secret_value()
        )

        if not verify_password(
            current_password,
            user.password_hash,
        ):

            raise UserOperationError(
                "Current password is incorrect."
            )

        if current_password == new_password:

            raise UserOperationError(
                "New password must be different."
            )

        user.password_hash = hash_password(
            new_password
        )

        self.repository.create_audit_log(
            action="PASSWORD_CHANGED",
            user_id=user.id,
            entity_type="USER",
            entity_id=user.id,
        )

        self.db.commit()