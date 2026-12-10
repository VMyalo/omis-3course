"""Gamification: experience points, badges and the leaderboard."""

from app.models import Badge, Course, User, UserBadge, XPEvent
from app.repositories.unit_of_work import UnitOfWork
from app.services.notifications import NotificationService

XP_LESSON = 10
XP_CORRECT_CHOICE = 5
XP_TEST_PASS = 25
XP_ASSIGNMENT_GRADED = 15
XP_FORUM_ANSWER = 10

# code, name, description, icon
DEFAULT_BADGES: tuple[tuple[str, str, str, str], ...] = (
    ("first_step", "Первый шаг", "Завершил первый урок", "footprints"),
    ("test_master", "Мастер тестов", "Сдал тест на высокий балл", "clipboard"),
    ("problem_solver", "Мастер решения проблем", "Помог одногруппнику в форуме", "life-buoy"),
    ("perfect_work", "Безупречная работа", "Получил максимальный балл за задание", "trophy"),
)


class GamificationService:
    def __init__(self, uow: UnitOfWork, notifications: NotificationService) -> None:
        self.uow = uow
        self.notifications = notifications

    def ensure_catalog(self) -> None:
        """Idempotently seed the badge catalogue."""
        for code, name, description, icon in DEFAULT_BADGES:
            self.uow.badges.ensure(code, name, description, icon)

    def award_xp(self, user: User, amount: int, reason: str) -> int:
        if amount <= 0:
            return 0
        user.xp += amount
        self.uow.xp_events.add(XPEvent(user_id=user.id, amount=amount, reason=reason))
        return amount

    def award_badge(self, user: User, code: str) -> Badge | None:
        """Award a badge once. Returns the badge or None if already owned."""
        badge = self.uow.badges.by_code(code)
        if badge is None:
            return None
        if self.uow.user_badges.get_pair(user.id, badge.id) is not None:
            return None
        self.uow.user_badges.add(UserBadge(user_id=user.id, badge_id=badge.id))
        self.notifications.notify(
            user,
            "Новый бейдж",
            f"Вам присуждён бейдж «{badge.name}».",
        )
        return badge

    def badges_of(self, user: User) -> list[Badge]:
        owned = self.uow.user_badges.by_user(user.id)
        return [badge for item in owned if (badge := self.uow.badges.get(item.badge_id))]

    def all_badges(self) -> list[Badge]:
        return self.uow.badges.all()

    def leaderboard(self, course: Course | None = None) -> list[User]:
        users = (
            self.uow.users.by_ids(self.uow.enrollments.student_ids(course.id))
            if course is not None
            else self.uow.users.all()
        )
        return sorted(users, key=lambda user: (-user.xp, user.id))

    def rank_of(self, user: User) -> int:
        for position, candidate in enumerate(self.leaderboard(), start=1):
            if candidate.id == user.id:
                return position
        return 0
