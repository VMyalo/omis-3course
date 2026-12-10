"""Assignment deadline, submission and grading rules."""

from datetime import UTC, datetime, timedelta

import pytest

from app.errors import (
    AlreadyExistsError,
    AlreadyGradedError,
    ForbiddenError,
    InvalidGradeError,
    NotFoundError,
)
from app.schemas import AssignmentCreate, CourseCreate, GradeIn, SubmissionIn
from app.services.facade import PlatformFacade
from tests.conftest import register_user


def soon(days: int = 1) -> datetime:
    return datetime.now(UTC).replace(tzinfo=None) + timedelta(days=days)


@pytest.fixture
def teacher(facade: PlatformFacade):
    return register_user(facade, role="teacher", email="teacher@example.com")


@pytest.fixture
def student(facade: PlatformFacade):
    return register_user(facade, email="student@example.com", group="IV-2")


@pytest.fixture
def course_id(facade: PlatformFacade, teacher) -> int:
    return facade.create_course(teacher, CourseCreate(title="Programming")).id


@pytest.fixture
def assignment_id(facade: PlatformFacade, teacher, course_id: int) -> int:
    return facade.create_assignment(
        teacher,
        course_id,
        AssignmentCreate(title="Homework 1", description="Write a function", deadline=soon()),
    ).id


def test_on_time_submission_notifies_teacher(
    facade: PlatformFacade, student, teacher, assignment_id: int
) -> None:
    facade.enroll(student, facade.assignments.require_assignment(assignment_id).course_id)

    submission = facade.submit_assignment(
        student, assignment_id, SubmissionIn(content="def foo(): pass")
    )

    assert submission.is_late is False
    assert submission.score is None
    assert any(
        note.title == "Новая работа на проверку"
        for note in facade.notifications.for_user(teacher.id)
    )
    assert [item.id for item in facade.my_submissions(student)] == [submission.id]


def test_late_submission_is_marked_and_duplicate_rejected(
    facade: PlatformFacade, student, teacher, course_id: int
) -> None:
    course = facade.courses.require_course(course_id)
    facade.enroll(student, course_id)
    assignment = facade.assignments.create(
        teacher,
        course_id,
        AssignmentCreate(title="Old homework", deadline=soon(-2)),
    )
    first = facade.assignments.submit(student, assignment.id, "solution")
    assert first.is_late is True

    with pytest.raises(AlreadyExistsError):
        facade.assignments.submit(student, assignment.id, "again")

    # Unsubmitted students are notified once and only once.
    other = register_user(facade, email="other@example.com")
    facade.enroll(other, course_id)
    assert facade.notify_overdue(teacher).notified == 1
    assert facade.notify_overdue(teacher).notified == 0
    assert course.teacher_id == teacher.id


def test_grading_awards_xp_badge_and_notifies_student(
    facade: PlatformFacade, student, teacher, assignment_id: int
) -> None:
    facade.enroll(student, facade.assignments.require_assignment(assignment_id).course_id)
    submission = facade.submit_assignment(student, assignment_id, SubmissionIn(content="work"))

    graded = facade.grade_submission(teacher, submission.id, GradeIn(score=100, feedback="Отлично"))

    assert graded.score == 100
    assert graded.feedback == "Отлично"
    assert graded.graded_at is not None
    assert student.xp >= 15
    assert {badge.code for badge in facade.gamification.badges_of(student)} >= {"perfect_work"}
    assert any(
        note.title == "Работа проверена" for note in facade.notifications.for_user(student.id)
    )

    with pytest.raises(AlreadyGradedError):
        facade.grade_submission(teacher, submission.id, GradeIn(score=50))


def test_grade_validation_and_permissions(
    facade: PlatformFacade, student, teacher, course_id: int, assignment_id: int
) -> None:
    facade.enroll(student, course_id)
    submission = facade.submit_assignment(student, assignment_id, SubmissionIn(content="work"))

    with pytest.raises(InvalidGradeError):
        facade.grade_submission(teacher, submission.id, GradeIn(score=101))

    intruder = register_user(facade, role="teacher", email="intruder@example.com")
    with pytest.raises(ForbiddenError):
        facade.grade_submission(intruder, submission.id, GradeIn(score=50))


def test_teacher_lists_all_submissions_and_pending_review(
    facade: PlatformFacade, student, teacher, course_id: int, assignment_id: int
) -> None:
    facade.enroll(student, course_id)
    submission = facade.submit_assignment(student, assignment_id, SubmissionIn(content="work"))

    course_submissions = facade.submissions(teacher, course_id)
    assert [item.id for item in course_submissions] == [submission.id]
    assert [item.id for item in facade.assignments.pending_review(teacher)] == [submission.id]

    facade.grade_submission(teacher, submission.id, GradeIn(score=70))
    assert facade.assignments.pending_review(teacher) == []


def test_missing_assignment_and_submission_raise_not_found(facade: PlatformFacade, teacher) -> None:
    with pytest.raises(NotFoundError):
        facade.assignments.require_assignment(999)

    with pytest.raises(NotFoundError):
        facade.assignments.require_submission(999)


def test_overdue_reporting_ignores_other_teachers(facade: PlatformFacade, teacher) -> None:
    other = register_user(facade, role="teacher", email="other-teacher@example.com")
    other_course = facade.create_course(other, CourseCreate(title="Other course")).id
    student = register_user(facade, email="foreign-student@example.com")
    facade.enroll(student, other_course)
    facade.assignments.create(
        other,
        other_course,
        AssignmentCreate(title="Foreign", deadline=soon(-3)),
    )

    assert facade.notify_overdue(teacher).notified == 0
    assert facade.notify_overdue(other).notified == 1
