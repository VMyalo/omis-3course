"""Repositories for XP events and badges."""

from sqlalchemy import select

from app.models import Badge, UserBadge, XPEvent
from app.repositories.base import BaseRepository


class BadgeRepository(BaseRepository[Badge]):
    model = Badge

    def by_code(self, code: str) -> Badge | None:
        return self.session.scalar(select(Badge).where(Badge.code == code))

    def ensure(self, code: str, name: str, description: str, icon: str) -> Badge:
        badge = self.by_code(code)
        if badge is None:
            badge = self.add(Badge(code=code, name=name, description=description, icon=icon))
        return badge


class UserBadgeRepository(BaseRepository[UserBadge]):
    model = UserBadge

    def get_pair(self, user_id: int, badge_id: int) -> UserBadge | None:
        statement = select(UserBadge).where(
            UserBadge.user_id == user_id, UserBadge.badge_id == badge_id
        )
        return self.session.scalar(statement)

    def by_user(self, user_id: int) -> list[UserBadge]:
        return self.find_by(user_id=user_id)


class XPEventRepository(BaseRepository[XPEvent]):
    model = XPEvent

    def by_user(self, user_id: int) -> list[XPEvent]:
        return self.find_by(user_id=user_id)
