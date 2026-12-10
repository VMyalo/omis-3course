"""Grading rules, interactive lessons and test submissions."""

from typing import Any

import pytest

from app.errors import InvalidAnswerError, NotFoundError
from app.models import Question
from app.schemas import (
    CourseCreate,
    LessonCompleteIn,
    LessonCreate,
    ModuleCreate,
    QuestionIn,
    TestCreate,
)
from app.services.facade import PlatformFacade
from app.services.grading import grade_question
from tests.conftest import register_user


@pytest.mark.parametrize(
    ("question_type", "correct", "answer", "expected"),
    [
        ("single_choice", "B", " B ", 2.0),
        ("single_choice", "B", "A", 0.0),
        ("text", ["photosynthesis", "фотосинтез"], "PHOTOSYNTHESIS occurs", 2.0),
        ("text", "capital", "small town", 0.0),
        ("matching", {"a": "1", "b": "2"}, {"b": "2", "a": "1"}, 4.0),
        ("matching", {"a": "1"}, {"a": "2"}, 0.0),
    ],
)
def test_grade_question(question_type: str, correct: Any, answer: Any, expected: float) -> None:
    question = Question(test_id=1, type=question_type, prompt="Q", points=2, correct_answer=correct)
    if question_type == "matching":
        question.points = 4

    earned, is_correct = grade_question(question, answer)

    assert earned == expected
    assert is_correct == (expected > 0)


@pytest.mark.parametrize(
    ("question_type", "correct", "answer"),
    [
        ("single_choice", "B", "Z"),
        ("matching", {"a": "1"}, "not a dict"),
        ("unknown", "x", "x"),
    ],
)
def test_invalid_answers_raise(question_type: str, correct: Any, answer: Any) -> None:
    question = Question(test_id=1, type=question_type, prompt="Q", points=1, correct_answer=correct)
    if question_type == "single_choice":
        question.options = ["A", "B"]
    with pytest.raises(InvalidAnswerError):
        grade_question(question, answer)


@pytest.fixture
def teacher(facade: PlatformFacade):
    return register_user(facade, role="teacher", email="teacher@example.com")


@pytest.fixture
def student(facade: PlatformFacade):
    return register_user(facade, email="student@example.com")


@pytest.fixture
def course_id(facade: PlatformFacade, teacher) -> int:
    return facade.create_course(teacher, CourseCreate(title="Biology")).id


def make_lesson(facade: PlatformFacade, teacher, course_id: int, *, interactive: bool):
    module = facade.add_module(teacher, course_id, ModuleCreate(title="Cells"))
    return facade.add_lesson(
        teacher,
        module.id,
        LessonCreate(
            title="Mitochondria",
            content="Powerhouse",
            interaction_prompt="Where is ATP made?" if interactive else None,
            interaction_options=["Nucleus", "Mitochondria"] if interactive else None,
            interaction_correct="Mitochondria" if interactive else None,
        ),
    )


def test_lesson_completion_is_idempotent_and_rewards_xp(
    facade: PlatformFacade, student, teacher, course_id: int
) -> None:
    lesson = make_lesson(facade, teacher, course_id, interactive=True)
    facade.enroll(student, course_id)

    first = facade.complete_lesson(
        student,
        lesson.id,
        LessonCompleteIn(choice_answer="Mitochondria", seconds_spent=120),
    )
    second = facade.complete_lesson(
        student, lesson.id, LessonCompleteIn(choice_answer="Mitochondria")
    )

    assert first.xp_earned == 15  # 10 for the lesson + 5 for the correct interaction
    assert first.correct is True
    assert first.progress_pct == 100.0
    assert second.xp_earned == 0
    assert student.xp == 15
    assert {badge.code for badge in facade.gamification.badges_of(student)} == {"first_step"}
    assert facade.uow.activities.find_by(user_id=student.id)[0].seconds == 120


def test_wrong_interaction_is_logged_without_xp(
    facade: PlatformFacade, student, teacher, course_id: int
) -> None:
    lesson = make_lesson(facade, teacher, course_id, interactive=True)
    facade.enroll(student, course_id)

    result = facade.complete_lesson(student, lesson.id, LessonCompleteIn(choice_answer="Nucleus"))

    assert result.correct is False
    assert result.xp_earned == 10
    assert any(
        activity.event_type == "interaction_error"
        for activity in facade.uow.activities.find_by(user_id=student.id)
    )


def test_create_test_and_submit_all_question_types(
    facade: PlatformFacade, student, teacher, course_id: int
) -> None:
    facade.enroll(student, course_id)
    test = facade.create_test(
        teacher,
        course_id,
        TestCreate(
            title="Cell quiz",
            topic="Cells",
            passing_score=60,
            questions=[
                QuestionIn(
                    type="single_choice",
                    prompt="Organelle?",
                    options=["Nucleus", "Mitochondria"],
                    correct_answer="Mitochondria",
                    points=2,
                ),
                QuestionIn(
                    type="text",
                    prompt="Process name?",
                    correct_answer=["respiration"],
                    points=2,
                    topic="Metabolism",
                ),
                QuestionIn(
                    type="matching",
                    prompt="Match pairs",
                    correct_answer={"a": "1", "b": "2"},
                    points=1,
                ),
            ],
        ),
    )
    questions = facade.learning.questions(test.id)
    assert len(questions) == 3

    student_view = facade.test(test.id)
    assert all(question.correct_answer is None for question in student_view.questions)
    assert facade.test(test.id, include_answers=True).questions[0].correct_answer == "Mitochondria"

    answers = {
        str(questions[0].id): "Mitochondria",
        str(questions[1].id): "cellular respiration",
        str(questions[2].id): {"a": "1", "b": "2"},
    }
    result = facade.submit_test(student, test.id, answers)

    assert result.score == 100.0
    assert result.passed is True
    assert result.earned_xp == 25
    assert all(item.correct for item in result.per_question)
    assert student.xp == 25
    assert any(
        note.title == "Результат теста" for note in facade.notifications.for_user(student.id)
    )
    assert facade.learning.best_score(student, test.id) == 100.0
    assert len([t for t in facade.tests(course_id) if t.id == test.id]) == 1


def test_failed_test_logs_errors_per_topic_and_no_xp(
    facade: PlatformFacade, student, teacher, course_id: int
) -> None:
    facade.enroll(student, course_id)
    test = facade.create_test(
        teacher,
        course_id,
        TestCreate(
            title="Hard quiz",
            topic="Hard topic",
            questions=[QuestionIn(type="text", prompt="Answer?", correct_answer="right", points=2)],
        ),
    )
    question = facade.learning.questions(test.id)[0]

    result = facade.submit_test(student, test.id, {str(question.id): "wrong"})

    assert result.score == 0.0
    assert result.earned_xp == 0
    assert student.xp == 0
    errors = [
        activity
        for activity in facade.uow.activities.find_by(user_id=student.id)
        if activity.event_type == "test_error"
    ]
    assert errors and errors[0].topic == "Hard topic"


def test_missing_test_raises_not_found(facade: PlatformFacade, student) -> None:
    with pytest.raises(NotFoundError):
        facade.learning.require_test(999)
