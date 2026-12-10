"""Interactive lessons and automatically graded tests."""

from typing import Any

from app.errors import NotFoundError
from app.models import LessonProgress, Question, Test, TestAttempt, User
from app.repositories.unit_of_work import UnitOfWork
from app.schemas import LessonCompleteIn, LessonResult, QuestionResult, TestCreate, TestResult
from app.services.courses import CourseService
from app.services.gamification import XP_CORRECT_CHOICE, XP_LESSON, XP_TEST_PASS
from app.services.grading import grade_question


class LearningService:
    def __init__(self, uow: UnitOfWork, courses: CourseService) -> None:
        self.uow = uow
        self.courses = courses

    # -- interactive content ------------------------------------------------
    def complete_lesson(
        self, student: User, lesson_id: int, data: LessonCompleteIn
    ) -> LessonResult:
        lesson = self.courses.require_lesson(lesson_id)
        module = self.uow.modules.get(lesson.module_id)
        if module is None:
            raise NotFoundError()

        already_done = self.uow.lesson_progress.get_pair(student.id, lesson.id) is not None
        correct: bool | None = None
        if lesson.interaction_correct is not None:
            correct = data.choice_answer == lesson.interaction_correct

        if not already_done:
            self.uow.lesson_progress.add(
                LessonProgress(
                    user_id=student.id,
                    lesson_id=lesson.id,
                    choice_answer=data.choice_answer,
                    is_correct=correct,
                    seconds_spent=data.seconds_spent,
                )
            )
            self.uow.activities.log(
                student.id,
                "lesson_complete",
                course_id=module.course_id,
                seconds=data.seconds_spent,
            )
            if lesson.interaction_correct is not None and not correct:
                self.uow.activities.log(
                    student.id,
                    "interaction_error",
                    course_id=module.course_id,
                    topic=lesson.title,
                )

        return LessonResult(
            xp_earned=(0 if already_done else XP_LESSON + (XP_CORRECT_CHOICE if correct else 0)),
            correct=correct,
            progress_pct=self.courses.progress_pct(student, module.course_id),
        )

    # -- tests --------------------------------------------------------------
    def require_test(self, test_id: int) -> Test:
        test = self.uow.tests.get(test_id)
        if test is None:
            raise NotFoundError()
        return test

    def create_test(self, teacher: User, course_id: int, data: TestCreate) -> Test:
        course = self.courses.require_course(course_id)
        self.courses.assert_owns(teacher, course)
        test = self.uow.tests.add(
            Test(
                course_id=course.id,
                title=data.title.strip(),
                topic=data.topic,
                passing_score=data.passing_score,
            )
        )
        for question in data.questions:
            self.uow.questions.add(
                Question(
                    test_id=test.id,
                    type=question.type,
                    prompt=question.prompt,
                    options=question.options,
                    correct_answer=question.correct_answer,
                    points=question.points,
                    topic=question.topic or data.topic,
                )
            )
        return test

    def questions(self, test_id: int) -> list[Question]:
        return self.uow.questions.by_test(test_id)

    def submit_test(self, student: User, test_id: int, answers: dict[str, Any]) -> TestResult:
        test = self.require_test(test_id)
        self.courses.assert_enrolled(student, test.course_id)
        questions = self.questions(test.id)

        results: list[QuestionResult] = []
        earned_total = 0.0
        max_score = sum(question.points for question in questions)
        for question in questions:
            earned, correct = grade_question(question, answers.get(str(question.id)))
            earned_total += earned
            results.append(
                QuestionResult(
                    question_id=question.id,
                    prompt=question.prompt,
                    earned=earned,
                    max=question.points,
                    correct=correct,
                )
            )
            if not correct:
                self.uow.activities.log(
                    student.id,
                    "test_error",
                    course_id=test.course_id,
                    topic=question.topic,
                )

        score = round(earned_total / max_score * 100, 2) if max_score else 0.0
        passed = score >= test.passing_score
        self.uow.attempts.add(
            TestAttempt(
                test_id=test.id,
                user_id=student.id,
                score=score,
                passed=passed,
                answers=answers,
            )
        )
        return TestResult(
            score=score,
            max_score=max_score,
            passed=passed,
            earned_xp=XP_TEST_PASS if passed else 0,
            per_question=results,
        )

    def best_score(self, student: User, test_id: int) -> float | None:
        attempts = [
            attempt.score
            for attempt in self.uow.attempts.for_user(student.id)
            if attempt.test_id == test_id
        ]
        return max(attempts) if attempts else None
