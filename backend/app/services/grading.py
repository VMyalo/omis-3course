"""Pure answer-checking rules for the three question types."""

from typing import Any

from app.errors import InvalidAnswerError
from app.models import Question


def _normalize(value: Any) -> str:
    return str(value).strip().lower()


def grade_question(question: Question, answer: Any) -> tuple[float, bool]:
    """Return (earned points, is_correct) for one submitted answer."""
    expected = question.correct_answer

    if question.type == "single_choice":
        if question.options and _normalize(answer) not in map(_normalize, question.options):
            raise InvalidAnswerError()
        correct = _normalize(answer) == _normalize(expected)

    elif question.type == "text":
        accepted = expected if isinstance(expected, list) else [expected]
        text = _normalize(answer)
        correct = any(_normalize(keyword) in text for keyword in accepted)

    elif question.type == "matching":
        if not isinstance(answer, dict) or not isinstance(expected, dict):
            raise InvalidAnswerError()
        correct = bool(expected) and all(
            key in answer and _normalize(answer[key]) == _normalize(value)
            for key, value in expected.items()
        )

    else:
        raise InvalidAnswerError()

    return (float(question.points) if correct else 0.0), correct
