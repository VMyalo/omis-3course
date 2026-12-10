"""Shared fixtures: isolated in-memory database, real services, real API client."""

from collections.abc import Iterator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.config import Settings
from app.database import Database
from app.main import create_app
from app.models import User
from app.repositories.unit_of_work import UnitOfWork
from app.schemas import RegisterIn
from app.services.facade import PlatformFacade


@pytest.fixture
def settings() -> Settings:
    return Settings(
        _env_file=None,
        app_name="Test platform",
        debug=False,
        secret_key="unit-test-secret",
        jwt_algorithm="HS256",
        access_token_expire_minutes=60,
        database_url="sqlite://",
        db_echo=False,
        password_hash_iterations=1000,
        cors_origins="http://localhost:5173",
        admin_email="admin@test.local",
        admin_full_name="Test Admin",
        admin_password="adminpass",
    )


@pytest.fixture
def database(settings: Settings) -> Iterator[Database]:
    db = Database(settings)
    db.create_schema()
    try:
        yield db
    finally:
        db.engine.dispose()


@pytest.fixture
def session(database: Database) -> Iterator[Session]:
    session = database.session_factory()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def uow(session: Session) -> UnitOfWork:
    return UnitOfWork(session)


@pytest.fixture
def facade(uow: UnitOfWork, settings: Settings) -> PlatformFacade:
    platform = PlatformFacade(uow, settings)
    platform.bootstrap()
    return platform


@pytest.fixture
def app(settings: Settings) -> Iterator[FastAPI]:
    application = create_app(settings)
    try:
        yield application
    finally:
        application.state.database.engine.dispose()


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


def register_user(
    facade: PlatformFacade,
    role: str = "student",
    email: str = "user@example.com",
    group: str = "IV-1",
) -> User:
    """Test helper: create a user through the real registration flow."""
    return facade.auth.register(
        RegisterIn(
            email=email,
            full_name=f"Test {role}",
            password="password123",
            role=role,  # type: ignore[arg-type]
            group=group,
        )
    )
