import pytest

from app.security.password import (
    hash_password,
    verify_password,
)


TEST_PASSWORD = "DemoPassword@2027"


@pytest.fixture(scope="module")
def stored_hash():
    return hash_password(TEST_PASSWORD)


def test_password_hash_generation(stored_hash):
    assert stored_hash.startswith("$argon2id$")


def test_correct_password(stored_hash):
    assert verify_password(TEST_PASSWORD, stored_hash)


def test_incorrect_password(stored_hash):
    assert not verify_password("WrongPassword", stored_hash)


def test_empty_password_verification(stored_hash):
    assert not verify_password("", stored_hash)


def test_empty_hash():
    assert not verify_password(TEST_PASSWORD, "")


def test_invalid_hash():
    assert not verify_password(TEST_PASSWORD, "invalid-hash")


def test_empty_password_hashing():
    with pytest.raises(ValueError):
        hash_password("")


def test_random_salt(stored_hash):
    second_hash = hash_password(TEST_PASSWORD)

    assert stored_hash != second_hash

    assert verify_password(TEST_PASSWORD, second_hash)


def test_plaintext_not_stored(stored_hash):
    assert TEST_PASSWORD not in stored_hash


def test_database_column_compatibility(stored_hash):
    assert len(stored_hash) <= 255