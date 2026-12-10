"""Repositories for tests, questions and attempts."""

from sqlalchemy import select

from app.models import Question, Test, TestAttempt
from app.repositories.base import BaseRepository


class TestRepository(BaseRepository[Test]):
    model = Test

    def by_course(self, course_id: int) -> list[Test]:
        return self.find_by(course_id=course_id)


class QuestionRepository(BaseRepository[Question]):
    model = Question

    def by_test(self, test_id: int) -> list[Question]:
        statement = select(Question).where(Question.test_id == test_id).order_by(Question.id)
        return list(self.session.scalars(statement).all())


class TestAttemptRepository(BaseRepository[TestAttempt]):
    model = TestAttempt

    def for_user(self, user_id: int) -> list[TestAttempt]:
        return self.find_by(user_id=user_id)

    def for_test(self, test_id: int) -> list[TestAttempt]:
        return self.find_by(test_id=test_id)

    def latest_for_user_in_course(self, user_id: int, test_ids: list[int]) -> TestAttempt | None:
        if not test_ids:
            return None
        statement = (
            select(TestAttempt)
            .where(
                TestAttempt.user_id == user_id,
                TestAttempt.test_id.in_(test_ids),
            )
            .order_by(TestAttempt.submitted_at.desc(), TestAttempt.id.desc())
        )
        return self.session.scalars(statement).first()
