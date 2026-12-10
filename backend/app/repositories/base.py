"""Generic repository with the common persistence operations."""

from typing import Any, Generic, TypeVar

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import Base

ModelT = TypeVar("ModelT", bound=Base)


class BaseRepository(Generic[ModelT]):
    """CRUD primitives shared by every concrete repository."""

    model: type[ModelT]

    def __init__(self, session: Session) -> None:
        self.session = session

    def add(self, entity: ModelT) -> ModelT:
        self.session.add(entity)
        self.session.flush()
        return entity

    def get(self, entity_id: int) -> ModelT | None:
        return self.session.get(self.model, entity_id)

    def all(self) -> list[ModelT]:
        return list(self.session.scalars(select(self.model)).all())

    def find_by(self, **filters: Any) -> list[ModelT]:
        statement = select(self.model).filter_by(**filters)
        return list(self.session.scalars(statement).all())

    def delete(self, entity: ModelT) -> None:
        self.session.delete(entity)
        self.session.flush()
