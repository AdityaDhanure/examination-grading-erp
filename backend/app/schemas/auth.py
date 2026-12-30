from datetime import datetime
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    SecretStr,
    field_validator,
)

from app.security.roles import RoleCode


class LoginRequest(BaseModel):

    email: EmailStr

    password: SecretStr = Field(
        min_length=1,
        max_length=128,
    )

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value):
        return value.strip().lower()


class RoleResponse(BaseModel):

    id: int

    code: str

    name: str

    description: str | None = None

    model_config = ConfigDict(
        from_attributes=True
    )


class UserResponse(BaseModel):

    id: int

    full_name: str

    email: EmailStr

    is_active: bool

    role: RoleResponse

    last_login_at: datetime | None = None

    created_at: datetime

    model_config = ConfigDict(
        from_attributes=True
    )


class LoginResponse(BaseModel):

    access_token: str

    token_type: Literal["bearer"] = "bearer"

    expires_in: int

    user: UserResponse


class UserCreateRequest(BaseModel):

    full_name: str = Field(
        min_length=1,
        max_length=150,
    )

    email: EmailStr

    password: SecretStr = Field(
        min_length=12,
        max_length=128,
    )

    role_code: RoleCode

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, value):

        value = value.strip()

        if not value:
            raise ValueError(
                "Full name cannot be empty."
            )

        return value

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value):
        return value.strip().lower()

    @field_validator("password")
    @classmethod
    def validate_password(cls, value):

        if not value.get_secret_value().strip():
            raise ValueError(
                "Password cannot contain only whitespace."
            )

        return value


class UserStatusRequest(BaseModel):

    is_active: bool


class ChangePasswordRequest(BaseModel):

    current_password: SecretStr = Field(
        min_length=1,
        max_length=128,
    )

    new_password: SecretStr = Field(
        min_length=12,
        max_length=128,
    )

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, value):

        if not value.get_secret_value().strip():
            raise ValueError(
                "Password cannot contain only whitespace."
            )

        return value


class MessageResponse(BaseModel):

    message: str



class UserStatusUpdateRequest(BaseModel):

    is_active: bool


class PasswordChangeRequest(BaseModel):

    current_password: SecretStr = Field(
        min_length=1,
        max_length=128,
    )

    new_password: SecretStr = Field(
        min_length=12,
        max_length=128,
    )


class MessageResponse(BaseModel):

    message: str