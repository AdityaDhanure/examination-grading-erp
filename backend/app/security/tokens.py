from datetime import datetime, timedelta, timezone
from uuid import uuid4
import hashlib
import hmac

import jwt
from jwt.exceptions import InvalidTokenError

from app.config.settings import settings


TOKEN_ISSUER = "examination-grading-erp"
TOKEN_AUDIENCE = "examination-grading-api"
TOKEN_ALGORITHM = "HS256"


class TokenValidationError(Exception):
    """Raised when an access token is invalid or expired."""


def get_signing_key() -> str:
    """Return the configured JWT signing key."""

    secret = settings.JWT_SECRET_KEY.get_secret_value()

    if settings.JWT_ALGORITHM != TOKEN_ALGORITHM:
        raise RuntimeError("Unsupported JWT signing algorithm.")

    if len(secret) < 32 or "replace_with" in secret.lower():
        raise RuntimeError("Invalid JWT secret configuration.")

    return secret


def password_token_binding(password_hash: str) -> str:
    """Derive a token/session marker without exposing the stored password hash."""
    return hmac.new(
        get_signing_key().encode("utf-8"),
        ("erp-password-v1:" + password_hash).encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def token_matches_password(payload: dict, password_hash: str) -> bool:
    binding = payload.get("pwdv")
    return (
        isinstance(binding, str)
        and binding.isascii()
        and hmac.compare_digest(binding, password_token_binding(password_hash))
    )


def create_access_token(
    user_id: int,
    expires_delta: timedelta | None = None,
    *,
    password_hash: str | None = None,
) -> str:
    """Create a signed JWT access token."""

    if user_id <= 0:
        raise ValueError("Invalid user ID.")

    now = datetime.now(timezone.utc)

    token_lifetime = (
        expires_delta
        if expires_delta is not None
        else timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )
    )

    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + token_lifetime,
        "jti": str(uuid4()),
        "iss": TOKEN_ISSUER,
        "aud": TOKEN_AUDIENCE,
        "type": "access",
    }

    if password_hash is not None:
        payload["pwdv"] = password_token_binding(password_hash)

    return jwt.encode(
        payload,
        get_signing_key(),
        algorithm=TOKEN_ALGORITHM,
    )


def decode_access_token(token: str) -> dict:
    """Validate and decode a JWT access token."""

    try:
        payload = jwt.decode(
            token,
            get_signing_key(),
            algorithms=[TOKEN_ALGORITHM],
            issuer=TOKEN_ISSUER,
            audience=TOKEN_AUDIENCE,
            options={
                "require": [
                    "sub",
                    "iat",
                    "exp",
                    "jti",
                    "iss",
                    "aud",
                    "type",
                ],
            },
        )

        if payload.get("type") != "access":
            raise TokenValidationError("Invalid token type.")

        user_id = int(payload["sub"])

        if user_id <= 0:
            raise TokenValidationError("Invalid token subject.")

        return payload

    except (InvalidTokenError, ValueError, TypeError) as exc:
        raise TokenValidationError(
            "Invalid or expired access token."
        ) from exc