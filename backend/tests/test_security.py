"""Unit tests for password hashing and token handling."""

from datetime import UTC, datetime, timedelta

import pytest
from jose import jwt

from app.config import Settings
from app.errors import InvalidCredentialsError
from app.schemas import RegisterIn
from app.security import AuthGuard, PasswordHasher, TokenManager
from app.services.facade import PlatformFacade


def test_password_hash_is_salted_and_verifiable() -> None:
    hasher = PasswordHasher(iterations=500)
    first = hasher.hash("secret-password")
    second = hasher.hash("secret-password")

    assert first != second
    assert hasher.verify("secret-password", first)
    assert not hasher.verify("wrong-password", first)


@pytest.mark.parametrize("encoded", ["", "garbage", "pbkdf2_sha256$bad$00$zz"])
def test_password_hash_rejects_malformed_values(encoded: str) -> None:
    assert not PasswordHasher(100).verify("password", encoded)


def test_wrong_algorithm_is_rejected() -> None:
    assert not PasswordHasher(100).verify("password", "bcrypt$100$00$zz")


def test_token_roundtrip(settings: Settings) -> None:
    manager = TokenManager(settings)
    token = manager.create(42, "student")

    data = manager.decode(token)

    assert data.user_id == 42
    assert data.role == "student"


def test_invalid_token_raises_domain_error(settings: Settings) -> None:
    with pytest.raises(InvalidCredentialsError):
        TokenManager(settings).decode("not-a-token")


def test_expired_token_is_rejected(settings: Settings) -> None:
    expired_settings = settings.model_copy(update={"access_token_expire_minutes": -10})
    token = TokenManager(expired_settings).create(1, "student")

    with pytest.raises(InvalidCredentialsError):
        TokenManager(settings).decode(token)


def test_token_without_subject_is_rejected(settings: Settings) -> None:
    token = jwt.encode(
        {"role": "student", "exp": datetime.now(UTC) + timedelta(minutes=5)},
        settings.secret_key,
        algorithm=settings.jwt_algorithm,
    )

    with pytest.raises(InvalidCredentialsError):
        TokenManager(settings).decode(token)


def test_auth_guard_loads_existing_user(facade: PlatformFacade, settings: Settings) -> None:
    user = facade.auth.register(
        RegisterIn(
            email="guard@example.com",
            full_name="Guard User",
            password="password123",
            role="student",
        )
    )
    tokens = TokenManager(settings)
    guard = AuthGuard(tokens, facade.auth.current_by_id)

    assert guard.current_user(tokens.create(user.id, "student")).id == user.id


def test_auth_guard_rejects_deleted_user(settings: Settings) -> None:
    guard = AuthGuard(TokenManager(settings), lambda _: None)

    with pytest.raises(InvalidCredentialsError):
        guard.current_user(TokenManager(settings).create(999, "student"))
