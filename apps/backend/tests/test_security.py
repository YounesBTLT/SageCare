"""Tests de la politique de mot de passe Argon2."""

import pytest

from apps.backend.app.core.security import (
    WeakPasswordError,
    hash_password,
    validate_password,
    verify_password,
)


def test_hash_password_is_not_plain_text() -> None:
    password = "StrongPass123"
    hashed = hash_password(password)
    assert hashed != password
    assert hashed.startswith("$argon2")


def test_verify_password_accepts_correct_password() -> None:
    hashed = hash_password("StrongPass123")
    assert verify_password("StrongPass123", hashed) is True


def test_verify_password_rejects_wrong_password() -> None:
    hashed = hash_password("StrongPass123")
    assert verify_password("WrongPass999", hashed) is False


@pytest.mark.parametrize("password", ["short1", "onlyletters", "1234567890"])
def test_weak_password_is_rejected(password: str) -> None:
    with pytest.raises(WeakPasswordError):
        validate_password(password, min_length=10)
