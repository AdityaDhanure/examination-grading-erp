from datetime import timedelta

import pytest

from app.config.settings import settings
from app.security.tokens import (
    TOKEN_ISSUER,
    TOKEN_AUDIENCE,
    TokenValidationError,
    create_access_token,
    decode_access_token,
)


def test_access_token_generation():
    token = create_access_token(1)

    assert isinstance(token, str)
    assert len(token.split(".")) == 3


def test_valid_token_decoding():
    token = create_access_token(1)
    payload = decode_access_token(token)

    assert payload["sub"] == "1"


def test_token_type():
    payload = decode_access_token(
        create_access_token(1)
    )

    assert payload["type"] == "access"


def test_token_issuer():
    payload = decode_access_token(
        create_access_token(1)
    )

    assert payload["iss"] == TOKEN_ISSUER


def test_token_audience():
    payload = decode_access_token(
        create_access_token(1)
    )

    assert payload["aud"] == TOKEN_AUDIENCE


def test_token_expiration_duration():
    payload = decode_access_token(
        create_access_token(1)
    )

    expected_seconds = (
        settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    )

    assert payload["exp"] - payload["iat"] == expected_seconds


def test_expired_token():
    token = create_access_token(
        1,
        expires_delta=timedelta(seconds=-1),
    )

    with pytest.raises(TokenValidationError):
        decode_access_token(token)


def test_invalid_token():
    with pytest.raises(TokenValidationError):
        decode_access_token("invalid-token")


def test_empty_token():
    with pytest.raises(TokenValidationError):
        decode_access_token("")


def test_tampered_token():
    token = create_access_token(1)

    header, payload, signature = token.split(".")

    replacement = "A" if signature[0] != "A" else "B"

    tampered = (
        f"{header}.{payload}.{replacement}{signature[1:]}"
    )

    with pytest.raises(TokenValidationError):
        decode_access_token(tampered)


def test_unique_token_generation():
    assert create_access_token(1) != create_access_token(1)


def test_invalid_user_id():
    with pytest.raises(ValueError):
        create_access_token(0)