"""Test core utilities."""
import pytest

from core.security import (
    create_access_token,
    decode_token,
    generate_session_token,
    hash_password,
    verify_password,
)


def test_password_hashing():
    """Test password hashing and verification."""
    password = "my_secure_password_123"
    hashed = hash_password(password)

    assert hashed != password
    assert verify_password(password, hashed) is True
    assert verify_password("wrong_password", hashed) is False


def test_jwt_token_creation_and_decoding():
    """Test JWT token creation and decoding."""
    user_id = "123e4567-e89b-12d3-a456-426614174000"
    token = create_access_token(subject=user_id, extra_data={"email": "test@test.com"})

    assert isinstance(token, str)
    assert len(token) > 50

    payload = decode_token(token)
    assert payload is not None
    assert payload["sub"] == user_id
    assert payload["email"] == "test@test.com"
    assert payload["type"] == "access"


def test_session_token_generation():
    """Test session token generation."""
    token1 = generate_session_token()
    token2 = generate_session_token()

    assert isinstance(token1, str)
    assert isinstance(token2, str)
    assert token1 != token2
    assert len(token1) >= 32
