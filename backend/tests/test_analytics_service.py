"""Report metrics, adaptive suggestions and exports."""

from datetime import UTC, datetime, timedelta

import pytest

from app.errors import ReportUnavailableError
from app.schemas import (
    AssignmentCreate,
    ChatIn,
    CourseCreate,
    GradeIn,
    LessonCompleteIn,
    LessonCreate,
    ModuleCreate,
    PostIn,
    QuestionIn,
    SubmissionIn,
    TestCreate,
    ThreadCreate,
)
from app.services.facade import PlatformFacade
from tests.conftest import register_user


def build_populated_course(facade: PlatformFacade, teacher) -> tuple[int, object]:
    student = register_user(facade, email="analytics-student@example.com", group="IV-7")
    course = facade.create_course(teacher, CourseCreate(title="Statistics"))
    facade.enroll(student, course.id)

    module = facade.add_module(teacher, course.id, ModuleCreate(title="Module"))
    lesson = facade.add_lesson(teacher, module.id, LessonCreate(title="Lesson"))
    facade.complete_lesson(student, lesson.id, LessonCompleteIn(seconds_spent=600))

    assignment = facade.create_assignment(
        teacher,
        course.id,
        AssignmentCreate(
            title="Task", deadline=datetime.now(UTC).replace(tzinfo=None) + timedelta(days=2)
        ),
    )
    submission = facade.submit_assignment(student, assignment.id, SubmissionIn(content="answer"))
    facade.grade_submission(teacher, submission.id, GradeIn(score=80))

    test = facade.create_test(
        teacher,
        course.id,
        TestCreate(
            title="Quiz",
            topic="Distributions",
            questions=[
                QuestionIn(type="text", prompt="Q1", correct_answer="yes", points=2),
                QuestionIn(type="text", prompt="Q2", correct_answer="no", points=2),
            ],
        ),
    )
    questions = facade.learning.questions(test.id)
    facade.submit_test(student, test.id, {str(questions[0].id): "nope", str(questions[1].id): "no"})

    thread = facade.create_thread(
        student, course.id, ThreadCreate(title="Question", content="Need help")
    )
    facade.reply(student, thread.id, PostIn(content="Follow-up"))
    facade.chat(student, course.id, ChatIn(content="hi"))
    return course.id, student


@pytest.fixture
def teacher(facade: PlatformFacade):
    return register_user(facade, role="teacher", email="teacher@example.com")


def test_course_report_metrics_and_suggestion(facade: PlatformFacade, teacher) -> None:
    course_id, _ = build_populated_course(facade, teacher)

    report = facade.course_report(course_id, 30)

    assert report.course_id == course_id
    assert report.students_count == 1
    assert report.average_grade == 65.0  # assignment 80 and test 50
    assert report.assignment_completion_pct == 100.0
    assert report.course_completion_pct == 100.0
    assert report.engagement_minutes == 10.0
    assert report.discussion_activity == 3
    assert [item.topic for item in report.error_topics] == ["Distributions"]
    assert report.suggestion is not None and "Distributions" in report.suggestion


def test_report_without_students_is_unavailable(facade: PlatformFacade, teacher) -> None:
    course_id = facade.create_course(teacher, CourseCreate(title="Empty")).id

    with pytest.raises(ReportUnavailableError):
        facade.course_report(course_id, 30)

    with pytest.raises(ReportUnavailableError):
        facade.group_report("missing-group", 30)


def test_group_report(facade: PlatformFacade, teacher) -> None:
    build_populated_course(facade, teacher)

    report = facade.group_report("IV-7", 30)

    assert report.group == "IV-7"
    assert report.students_count == 1
    assert report.average_grade == 65.0  # assignment 80 and test 50


def test_exports_contain_report_data(facade: PlatformFacade, teacher) -> None:
    course_id, _ = build_populated_course(facade, teacher)
    report = facade.course_report(course_id, 30)

    csv_text = facade.analytics.export_csv(report)
    pdf_bytes = facade.analytics.export_pdf(report)

    assert "Средний балл" in csv_text
    assert "Distributions" in csv_text
    assert report.suggestion in csv_text
    assert pdf_bytes.startswith(b"%PDF")
    assert len(pdf_bytes) > 500


def test_report_without_grades_or_lessons_is_zeroed(facade: PlatformFacade, teacher) -> None:
    student = register_user(facade, email="plain@example.com")
    course_id = facade.create_course(teacher, CourseCreate(title="No data")).id
    facade.enroll(student, course_id)

    report = facade.course_report(course_id, 30)

    assert report.average_grade == 0.0
    assert report.course_completion_pct == 0.0
    assert report.assignment_completion_pct == 0.0
    assert report.suggestion is None
