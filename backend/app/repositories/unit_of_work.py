"""Aggregates all repositories behind one unit of work."""

from sqlalchemy.orm import Session

from app.repositories.analytics import ActivityRepository, NotificationRepository
from app.repositories.assignments import AssignmentRepository, SubmissionRepository
from app.repositories.base import BaseRepository
from app.repositories.community import (
    ChatMessageRepository,
    ForumPostRepository,
    ForumThreadRepository,
)
from app.repositories.courses import (
    CourseRepository,
    EnrollmentRepository,
    LessonProgressRepository,
    LessonRepository,
    ModuleRepository,
)
from app.repositories.gamification import (
    BadgeRepository,
    UserBadgeRepository,
    XPEventRepository,
)
from app.repositories.learning import (
    QuestionRepository,
    TestAttemptRepository,
    TestRepository,
)
from app.repositories.users import UserRepository


class UnitOfWork:
    """One session, one consistent set of repositories."""

    def __init__(self, session: Session) -> None:
        self.session = session
        self.users = UserRepository(session)
        self.courses = CourseRepository(session)
        self.enrollments = EnrollmentRepository(session)
        self.modules = ModuleRepository(session)
        self.lessons = LessonRepository(session)
        self.lesson_progress = LessonProgressRepository(session)
        self.tests = TestRepository(session)
        self.questions = QuestionRepository(session)
        self.attempts = TestAttemptRepository(session)
        self.assignments = AssignmentRepository(session)
        self.submissions = SubmissionRepository(session)
        self.threads = ForumThreadRepository(session)
        self.posts = ForumPostRepository(session)
        self.messages = ChatMessageRepository(session)
        self.badges = BadgeRepository(session)
        self.user_badges = UserBadgeRepository(session)
        self.xp_events = XPEventRepository(session)
        self.activities = ActivityRepository(session)
        self.notifications = NotificationRepository(session)

    def commit(self) -> None:
        self.session.commit()

    def repositories(self) -> list[object]:
        """Exposed for introspection / tests."""
        return [repo for repo in vars(self).values() if isinstance(repo, BaseRepository)]
