"""Application facade: the single entry point used by the HTTP layer.

It wires the services together (plain constructor injection, no DI framework)
and orchestrates use cases that span more than one aggregate.
"""

from typing import Any

from app.config import Settings
from app.errors import NotFoundError
from app.models import Test, User
from app.repositories.unit_of_work import UnitOfWork
from app.schemas import (
    AcceptIn,
    AssignmentCreate,
    AssignmentOut,
    BadgeOut,
    ChatIn,
    ChatOut,
    CountOut,
    CourseCreate,
    CourseOut,
    EnrollmentOut,
    GamificationOut,
    GradeIn,
    LessonCompleteIn,
    LessonCreate,
    LessonOut,
    LessonResult,
    LoginOut,
    ModuleCreate,
    ModuleOut,
    NotificationOut,
    PostIn,
    PostOut,
    QuestionOut,
    RegisterIn,
    ReportOut,
    SubmissionIn,
    SubmissionOut,
    TestCreate,
    TestOut,
    TestResult,
    ThreadCreate,
    ThreadOut,
    UserOut,
)
from app.security import AuthGuard, PasswordHasher, TokenManager
from app.services.analytics import AnalyticsService
from app.services.assignments import AssignmentService
from app.services.auth import AuthService
from app.services.courses import CourseService
from app.services.forum import ForumService
from app.services.gamification import (
    XP_ASSIGNMENT_GRADED,
    XP_FORUM_ANSWER,
    GamificationService,
)
from app.services.learning import LearningService
from app.services.notifications import NotificationService


class PlatformFacade:
    """Unified interface over the platform's services."""

    def __init__(self, uow: UnitOfWork, settings: Settings) -> None:
        self.uow = uow
        self.settings = settings
        self.hasher = PasswordHasher(settings.password_hash_iterations)
        self.tokens = TokenManager(settings)
        self.auth = AuthService(uow, self.hasher, self.tokens, settings)
        self.notifications = NotificationService(uow)
        self.gamification = GamificationService(uow, self.notifications)
        self.courses = CourseService(uow)
        self.learning = LearningService(uow, self.courses)
        self.assignments = AssignmentService(uow, self.courses)
        self.forum = ForumService(uow, self.courses)
        self.analytics = AnalyticsService(uow, self.courses)
        self.guard = AuthGuard(self.tokens, self.auth.current_by_id)

    # -- bootstrap ----------------------------------------------------------
    def bootstrap(self) -> None:
        self.auth.bootstrap_admin()
        self.gamification.ensure_catalog()

    # -- auth ---------------------------------------------------------------
    def register(self, data: RegisterIn) -> UserOut:
        return UserOut.model_validate(self.auth.register(data))

    def login(self, email: str, password: str) -> LoginOut:
        user = self.auth.authenticate(email, password)
        return LoginOut(
            access_token=self.auth.issue_token(user),
            user=UserOut.model_validate(user),
        )

    def current_user(self, token: str) -> User:
        return self.guard.current_user(token)

    def user_out(self, user_id: int) -> UserOut:
        user = self.uow.users.get(user_id)
        if user is None:
            raise NotFoundError()
        return UserOut.model_validate(user)

    # -- courses ------------------------------------------------------------
    def create_course(self, teacher: User, data: CourseCreate) -> CourseOut:
        return self._course_out(self.courses.create(teacher, data))

    def courses_all(self) -> list[CourseOut]:
        return [self._course_out(course) for course in self.courses.all()]

    def courses_enrolled(self, student: User) -> list[CourseOut]:
        return [self._course_out(course) for course in self.courses.enrolled(student)]

    def course_details(self, course_id: int) -> CourseOut:
        course = self.courses.require_course(course_id)
        modules = [
            ModuleOut.model_validate(module).model_copy(
                update={
                    "lessons": [
                        LessonOut.model_validate(lesson)
                        for lesson in self.uow.lessons.by_module(module.id)
                    ]
                }
            )
            for module in self.courses.modules(course.id)
        ]
        return self._course_out(course, modules=modules)

    def enroll(self, student: User, course_id: int) -> EnrollmentOut:
        return EnrollmentOut.model_validate(self.courses.enroll(student, course_id))

    def add_module(self, teacher: User, course_id: int, data: ModuleCreate) -> ModuleOut:
        return ModuleOut.model_validate(self.courses.add_module(teacher, course_id, data))

    def add_lesson(self, teacher: User, module_id: int, data: LessonCreate) -> LessonOut:
        return LessonOut.model_validate(self.courses.add_lesson(teacher, module_id, data))

    def update_course(self, teacher: User, course_id: int, data: object) -> CourseOut:
        from app.schemas import CourseUpdate

        assert isinstance(data, CourseUpdate)
        return self._course_out(self.courses.update_course(teacher, course_id, data))

    def delete_course(self, teacher: User, course_id: int) -> None:
        self.courses.delete_course(teacher, course_id)

    def update_module(self, teacher: User, module_id: int, data: object) -> ModuleOut:
        from app.schemas import ModuleUpdate

        assert isinstance(data, ModuleUpdate)
        return ModuleOut.model_validate(self.courses.update_module(teacher, module_id, data))

    def delete_module(self, teacher: User, module_id: int) -> None:
        self.courses.delete_module(teacher, module_id)

    def update_lesson(self, teacher: User, lesson_id: int, data: object) -> LessonOut:
        from app.schemas import LessonUpdate

        assert isinstance(data, LessonUpdate)
        return LessonOut.model_validate(self.courses.update_lesson(teacher, lesson_id, data))

    def delete_lesson(self, teacher: User, lesson_id: int) -> None:
        self.courses.delete_lesson(teacher, lesson_id)

    def lessons(self, course_id: int) -> list[LessonOut]:
        return [LessonOut.model_validate(item) for item in self.courses.lessons(course_id)]

    # -- learning -----------------------------------------------------------
    def complete_lesson(
        self, student: User, lesson_id: int, data: LessonCompleteIn
    ) -> LessonResult:
        result = self.learning.complete_lesson(student, lesson_id, data)
        if result.xp_earned:
            self.gamification.award_xp(student, result.xp_earned, "Урок завершён")
            self.gamification.award_badge(student, "first_step")
        return result

    def create_test(self, teacher: User, course_id: int, data: TestCreate) -> TestOut:
        return self._test_out(self.learning.create_test(teacher, course_id, data), True)

    def tests(self, course_id: int) -> list[TestOut]:
        self.courses.require_course(course_id)
        return [self._test_out(test, False) for test in self.uow.tests.by_course(course_id)]

    def test(self, test_id: int, include_answers: bool = False) -> TestOut:
        return self._test_out(self.learning.require_test(test_id), include_answers)

    def delete_test(self, teacher: User, test_id: int) -> None:
        test = self.learning.require_test(test_id)
        course = self.courses.require_course(test.course_id)
        self.courses.assert_owns(teacher, course)
        for attempt in self.uow.attempts.find_by(test_id=test.id):
            self.uow.attempts.delete(attempt)
        for question in self.uow.questions.by_test(test.id):
            self.uow.questions.delete(question)
        self.uow.tests.delete(test)

    def _test_out(self, test: Test, include_answers: bool) -> TestOut:
        questions = self.learning.questions(test.id)
        return TestOut.model_validate(test).model_copy(
            update={
                "questions": [
                    QuestionOut.model_validate(question).model_copy(
                        update={
                            "correct_answer": (question.correct_answer if include_answers else None)
                        }
                    )
                    for question in questions
                ]
            }
        )

    def submit_test(self, student: User, test_id: int, answers: dict[str, Any]) -> TestResult:
        result = self.learning.submit_test(student, test_id, answers)
        if result.earned_xp:
            self.gamification.award_xp(student, result.earned_xp, "Тест сдан")
            if result.score >= 90:
                self.gamification.award_badge(student, "test_master")
        self.notifications.notify(
            student,
            "Результат теста",
            f"Вы набрали {result.score} из 100. Тест {'сдан' if result.passed else 'не сдан'}.",
        )
        return result

    # -- assignments --------------------------------------------------------
    def create_assignment(
        self, teacher: User, course_id: int, data: AssignmentCreate
    ) -> AssignmentOut:
        assignment = self.assignments.create(teacher, course_id, data)
        for student_id in self.uow.enrollments.student_ids(course_id):
            self.notifications.notify(
                student_id,
                "Новое задание",
                f"Добавлено задание «{assignment.title}».",
            )
        return AssignmentOut.model_validate(assignment)

    def course_assignments(self, course_id: int) -> list[AssignmentOut]:
        self.courses.require_course(course_id)
        return [
            AssignmentOut.model_validate(item) for item in self.uow.assignments.by_course(course_id)
        ]

    def submit_assignment(
        self, student: User, assignment_id: int, data: SubmissionIn
    ) -> SubmissionOut:
        submission = self.assignments.submit(student, assignment_id, data.content)
        assignment = self.assignments.require_assignment(assignment_id)
        course = self.courses.require_course(assignment.course_id)
        self.notifications.notify(
            course.teacher_id,
            "Новая работа на проверку",
            f"Студент {student.full_name} сдал «{assignment.title}».",
        )
        return SubmissionOut.model_validate(submission).model_copy(
            update={"student_name": student.full_name}
        )

    def submissions(self, teacher: User, course_id: int) -> list[SubmissionOut]:
        return [
            SubmissionOut.model_validate(item).model_copy(
                update={"student_name": self._user_name(item.student_id)}
            )
            for item in self.assignments.submissions_of_course(teacher, course_id)
        ]

    def my_submissions(self, student: User) -> list[SubmissionOut]:
        return [
            SubmissionOut.model_validate(item).model_copy(update={"student_name": student.full_name})
            for item in self.assignments.mine(student)
        ]

    def grade_submission(self, teacher: User, submission_id: int, data: GradeIn) -> SubmissionOut:
        submission = self.assignments.grade(teacher, submission_id, data)
        assignment = self.assignments.require_assignment(submission.assignment_id)
        student = self.uow.users.get(submission.student_id)
        if student is not None:
            if data.score >= assignment.max_score * 0.6:
                self.gamification.award_xp(
                    student, XP_ASSIGNMENT_GRADED, f"Задание «{assignment.title}»"
                )
            if data.score == assignment.max_score:
                self.gamification.award_badge(student, "perfect_work")
            self.notifications.notify(
                student,
                "Работа проверена",
                f"«{assignment.title}»: {data.score}/{assignment.max_score}. "
                f"{data.feedback or ''}".strip(),
            )
        return SubmissionOut.model_validate(submission)

    def notify_overdue(self, teacher: User) -> CountOut:
        return CountOut(notified=self.assignments.notify_overdue(teacher))

    # -- forum --------------------------------------------------------------
    def create_thread(self, user: User, course_id: int, data: ThreadCreate) -> ThreadOut:
        thread = self.forum.create_thread(user, course_id, data)
        self.forum.reply(user, thread.id, PostIn(content=data.content))
        return self.thread_out(thread.id)

    def threads(self, course_id: int) -> list[ThreadOut]:
        return [self.thread_out(item.id) for item in self.forum.threads(course_id)]

    def _user_name(self, user_id: int) -> str | None:
        user = self.uow.users.get(user_id)
        return user.full_name if user is not None else None

    def _course_out(self, course: object, *, modules: list[ModuleOut] | None = None) -> CourseOut:
        from app.models import Course

        assert isinstance(course, Course)
        out = CourseOut.model_validate(course).model_copy(
            update={"teacher_name": self._user_name(course.teacher_id)}
        )
        if modules is not None:
            out = out.model_copy(update={"modules": modules})
        return out

    def thread_out(self, thread_id: int) -> ThreadOut:
        thread = self.forum.require_thread(thread_id)
        posts = [
            PostOut.model_validate(post).model_copy(
                update={"author_name": self._user_name(post.author_id)}
            )
            for post in self.forum.posts(thread.id)
        ]
        return ThreadOut.model_validate(thread).model_copy(
            update={"author_name": self._user_name(thread.author_id), "posts": posts}
        )

    def reply(self, user: User, thread_id: int, data: PostIn) -> PostOut:
        post = self.forum.reply(user, thread_id, data)
        return PostOut.model_validate(post).model_copy(update={"author_name": user.full_name})

    def accept_answer(self, user: User, thread_id: int, data: AcceptIn) -> PostOut:
        post = self.forum.accept_answer(user, thread_id, data)
        author = self.uow.users.get(post.author_id)
        if author is not None and author.id != user.id:
            self.gamification.award_xp(author, XP_FORUM_ANSWER, "Помощь одногруппнику")
            self.gamification.award_badge(author, "problem_solver")
        return PostOut.model_validate(post).model_copy(
            update={"author_name": author.full_name if author else None}
        )

    def chat(self, user: User, course_id: int, data: ChatIn) -> ChatOut:
        message = self.forum.chat(user, course_id, data)
        return ChatOut.model_validate(message).model_copy(update={"author_name": user.full_name})

    def messages(self, user: User, course_id: int, limit: int) -> list[ChatOut]:
        return [
            ChatOut.model_validate(item).model_copy(
                update={"author_name": self._user_name(item.author_id)}
            )
            for item in self.forum.messages(user, course_id, limit)
        ]

    # -- gamification -------------------------------------------------------
    def gamification_for(self, user: User) -> GamificationOut:
        return GamificationOut(
            xp=user.xp,
            rank=self.gamification.rank_of(user),
            badges=[BadgeOut.model_validate(badge) for badge in self.gamification.badges_of(user)],
        )

    def leaderboard(self) -> list[UserOut]:
        return [UserOut.model_validate(item) for item in self.gamification.leaderboard()]

    def badges(self) -> list[BadgeOut]:
        return [BadgeOut.model_validate(item) for item in self.gamification.all_badges()]

    # -- analytics & notifications -----------------------------------------
    def course_report(self, course_id: int, period_days: int) -> ReportOut:
        return self.analytics.course_report(course_id, period_days)

    def group_report(self, group: str, period_days: int) -> ReportOut:
        return self.analytics.group_report(group, period_days)

    def user_notifications(self, user: User) -> list[NotificationOut]:
        return [
            NotificationOut.model_validate(item) for item in self.notifications.for_user(user.id)
        ]

    def read_notification(self, user: User, notification_id: int) -> NotificationOut:
        return NotificationOut.model_validate(self.notifications.mark_read(user, notification_id))
