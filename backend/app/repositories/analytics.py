"""Repositories for analytics and notifications."""

from datetime import datetime

from sqlalchemy import func, select

from app.models import Activity, Notification
from app.repositories.base import BaseRepository


class ActivityRepository(BaseRepository[Activity]):
    model = Activity

    def log(
        self,
        user_id: int,
        event_type: str,
        course_id: int | None = None,
        topic: str | None = None,
        seconds: int = 0,
    ) -> Activity:
        return self.add(
            Activity(
                user_id=user_id,
                course_id=course_id,
                event_type=event_type,
                topic=topic,
                seconds=seconds,
            )
        )

    def error_topics(self, course_id: int, since: datetime) -> list[tuple[str, int]]:
        statement = (
            select(Activity.topic, func.count(Activity.id))
            .where(
                Activity.course_id == course_id,
                Activity.event_type == "test_error",
                Activity.created_at >= since,
                Activity.topic.is_not(None),
            )
            .group_by(Activity.topic)
            .order_by(func.count(Activity.id).desc())
        )
        return [(str(topic), int(count)) for topic, count in self.session.execute(statement).all()]

    def engagement_seconds(
        self, user_ids: list[int], course_id: int | None, since: datetime
    ) -> int:
        if not user_ids:
            return 0
        statement = select(func.coalesce(func.sum(Activity.seconds), 0)).where(
            Activity.user_id.in_(user_ids),
            Activity.created_at >= since,
        )
        if course_id is not None:
            statement = statement.where(Activity.course_id == course_id)
        return int(self.session.scalar(statement) or 0)

    def errors_count(self, user_ids: list[int], course_id: int | None) -> int:
        if not user_ids:
            return 0
        statement = select(func.count(Activity.id)).where(
            Activity.user_id.in_(user_ids),
            Activity.event_type == "test_error",
        )
        if course_id is not None:
            statement = statement.where(Activity.course_id == course_id)
        return int(self.session.scalar(statement) or 0)

    def discussion_count(self, user_ids: list[int], course_id: int | None) -> int:
        if not user_ids:
            return 0
        statement = select(func.count(Activity.id)).where(
            Activity.user_id.in_(user_ids),
            Activity.event_type.in_(["forum_post", "chat_message"]),
        )
        if course_id is not None:
            statement = statement.where(Activity.course_id == course_id)
        return int(self.session.scalar(statement) or 0)


class NotificationRepository(BaseRepository[Notification]):
    model = Notification

    def for_user(self, user_id: int, limit: int = 50) -> list[Notification]:
        statement = (
            select(Notification)
            .where(Notification.user_id == user_id)
            .order_by(Notification.created_at.desc(), Notification.id.desc())
            .limit(limit)
        )
        return list(self.session.scalars(statement).all())

    def has_message(self, user_id: int, message: str) -> bool:
        statement = select(Notification.id).where(
            Notification.user_id == user_id, Notification.message == message
        )
        return self.session.scalars(statement).first() is not None
