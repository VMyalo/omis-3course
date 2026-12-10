"""In-app notification service."""

from app.errors import ForbiddenError, NotFoundError
from app.models import Notification, User
from app.repositories.unit_of_work import UnitOfWork


class NotificationService:
    def __init__(self, uow: UnitOfWork) -> None:
        self.uow = uow

    def notify(self, user: User | int, title: str, message: str) -> Notification:
        user_id = user.id if isinstance(user, User) else user
        return self.uow.notifications.add(
            Notification(user_id=user_id, title=title, message=message)
        )

    def for_user(self, user_id: int, limit: int = 50) -> list[Notification]:
        return self.uow.notifications.for_user(user_id, limit)

    def mark_read(self, user: User, notification_id: int) -> Notification:
        notification = self.uow.notifications.get(notification_id)
        if notification is None:
            raise NotFoundError()
        if notification.user_id != user.id:
            raise ForbiddenError()
        notification.is_read = True
        return notification

    def has_message(self, user_id: int, message: str) -> bool:
        return self.uow.notifications.has_message(user_id, message)
