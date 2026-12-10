"""User repository."""

from sqlalchemy import select

from app.models import User
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    model = User

    def get_by_email(self, email: str) -> User | None:
        return self.session.scalar(select(User).where(User.email == email.lower()))

    def email_exists(self, email: str) -> bool:
        return self.get_by_email(email) is not None

    def top_by_xp(self, limit: int = 50) -> list[User]:
        statement = select(User).order_by(User.xp.desc(), User.id).limit(limit)
        return list(self.session.scalars(statement).all())

    def by_group(self, group: str) -> list[User]:
        return self.find_by(group=group)

    def by_ids(self, user_ids: list[int]) -> list[User]:
        if not user_ids:
            return []
        return list(self.session.scalars(select(User).where(User.id.in_(user_ids))).all())
