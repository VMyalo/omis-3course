"""Registration and credential verification tests."""

import pytest

from app.errors import EmailAlreadyExistsError, InvalidCredentialsError
from app.schemas import RegisterIn
from app.services.facade import PlatformFacade
from tests.conftest import register_user


def test_register_normalizes_email_and_hashes_password(facade: PlatformFacade) -> None:
    user = facade.auth.register(
        RegisterIn(
            email="  Student@Example.COM ",
            full_name="  Ivan Ivanov ",
            password="password123",
            role="student",
            group=" IV-1 ",
        )
    )

    assert user.email == "student@example.com"
    assert user.full_name == "Ivan Ivanov"
    assert user.group == "IV-1"
    assert user.hashed_password != "password123"
    assert facade.hasher.verify("password123", user.hashed_password)


def test_duplicate_email_is_rejected(facade: PlatformFacade) -> None:
    payload = RegisterIn(
        email="duplicate@example.com",
        full_name="First User",
        password="password123",
        role="student",
    )
    facade.auth.register(payload)

    with pytest.raises(EmailAlreadyExistsError):
        facade.auth.register(payload)


def test_authenticate_returns_user_for_valid_credentials(facade: PlatformFacade) -> None:
    register_user(facade, email="login@example.com")

    user = facade.auth.authenticate(" LOGIN@example.com ", "password123")

    assert user.email == "login@example.com"


@pytest.mark.parametrize(
    ("email", "password"),
    [
        ("missing@example.com", "password123"),
        ("login@example.com", "wrong-password"),
    ],
)
def test_authenticate_rejects_bad_credentials(
    facade: PlatformFacade, email: str, password: str
) -> None:
    register_user(facade, email="login@example.com")

    with pytest.raises(InvalidCredentialsError):
        facade.auth.authenticate(email, password)


def test_login_returns_bearer_token(facade: PlatformFacade) -> None:
    register_user(facade, email="token@example.com")

    result = facade.login("token@example.com", "password123")

    assert result.token_type == "bearer"
    assert facade.current_user(result.access_token).email == "token@example.com"


def test_admin_bootstrap_is_idempotent(facade: PlatformFacade) -> None:
    first = facade.auth.bootstrap_admin()
    second = facade.auth.bootstrap_admin()

    assert first.id == second.id
    assert first.role == "admin"
    assert facade.hasher.verify(facade.settings.admin_password, first.hashed_password)
