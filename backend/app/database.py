"""Database engine, session factory and unit-of-work scope."""

from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import Settings


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""


class Database:
    """Owns the engine and hands out request-scoped sessions."""

    def __init__(self, settings: Settings) -> None:
        in_memory = settings.database_url in {"sqlite://", "sqlite:///:memory:"}
        self.engine: Engine = create_engine(
            settings.database_url,
            echo=settings.db_echo,
            poolclass=StaticPool if in_memory else None,
            connect_args={"check_same_thread": False}
            if settings.database_url.startswith("sqlite")
            else {},
        )
        self.session_factory = sessionmaker(
            bind=self.engine,
            expire_on_commit=False,
            autoflush=False,
        )

    def create_schema(self) -> None:
        """Create all tables (lab-sized application, migrations are out of scope)."""
        Base.metadata.create_all(self.engine)

    @contextmanager
    def scope(self) -> Iterator[Session]:
        """Commit on success, roll back on error, always close the session."""
        session = self.session_factory()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()
