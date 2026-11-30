from __future__ import annotations

import jwt
import pytest

from services.profile.src.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_passwords_are_hashed_and_verified() -> None:
    password_hash = hash_password("correct horse battery staple")

    assert password_hash != "correct horse battery staple"
    assert verify_password("correct horse battery staple", password_hash)
    assert not verify_password("wrong password", password_hash)


def test_access_token_contains_identity_and_rejects_wrong_secret() -> None:
    token = create_access_token(
        user_id="u_test",
        email="student@example.com",
        secret="test-secret",
        minutes=5,
    )

    claims = decode_access_token(token, "test-secret")
    assert claims["sub"] == "u_test"
    assert claims["email"] == "student@example.com"

    with pytest.raises(jwt.PyJWTError):
        decode_access_token(token, "wrong-secret")
