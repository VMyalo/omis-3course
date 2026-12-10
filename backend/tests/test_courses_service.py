"""Course, module, lesson and enrolment rules."""

import pytest

from app.errors import AlreadyEnrolledError, ForbiddenError, NotFoundError
from app.schemas import CourseCreate, LessonCompleteIn, LessonCreate, ModuleCreate
from app.services.facade import PlatformFacade
from tests.conftest import register_user


@pytest.fixture
def teacher(facade: PlatformFacade):
    return register_user(facade, role="teacher", email="teacher@example.com")


@pytest.fixture
def student(facade: PlatformFacade):
    return register_user(facade, email="student@example.com")


def test_teacher_creates_course_and_student_enrolls(
    facade: PlatformFacade, teacher, student
) -> None:
    course = facade.create_course(
        teacher, CourseCreate(title="Algebra", description="Linear algebra", category="math")
    )
    assert course.teacher_id == teacher.id
    assert facade.courses_all()[0].title == "Algebra"

    enrollment = facade.enroll(student, course.id)
    assert enrollment.course_id == course.id
    assert [item.id for item in facade.courses_enrolled(student)] == [course.id]

    with pytest.raises(AlreadyEnrolledError):
        facade.enroll(student, course.id)


def test_student_cannot_create_course(facade: PlatformFacade, student) -> None:
    with pytest.raises(ForbiddenError):
        facade.create_course(student, CourseCreate(title="Hello"))


def test_modules_lessons_and_progress(facade: PlatformFacade, teacher, student) -> None:
    course = facade.create_course(teacher, CourseCreate(title="Physics"))
    facade.enroll(student, course.id)
    module = facade.add_module(teacher, course.id, ModuleCreate(title="Optics", position=1))
    first = facade.add_lesson(
        teacher, module.id, LessonCreate(title="Light", content="About light")
    )
    facade.add_lesson(teacher, module.id, LessonCreate(title="Lenses", content="About lenses"))

    details = facade.course_details(course.id)
    assert len(details.modules) == 1
    assert [lesson.title for lesson in details.modules[0].lessons] == ["Light", "Lenses"]
    assert facade.lessons(course.id)[0].id == first.id
    assert facade.courses.progress_pct(student, course.id) == 0.0

    facade.complete_lesson(student, first.id, LessonCompleteIn(seconds_spent=60))
    assert facade.courses.progress_pct(student, course.id) == 50.0


def test_only_course_owner_can_add_content(facade: PlatformFacade, teacher, student) -> None:
    course = facade.create_course(teacher, CourseCreate(title="History"))
    other_teacher = register_user(facade, role="teacher", email="other@example.com")

    with pytest.raises(ForbiddenError):
        facade.add_module(other_teacher, course.id, ModuleCreate(title="Intro"))

    module = facade.add_module(teacher, course.id, ModuleCreate(title="Intro"))
    with pytest.raises(ForbiddenError):
        facade.add_lesson(student, module.id, LessonCreate(title="Lesson"))


def test_missing_resources_raise_not_found(facade: PlatformFacade, teacher) -> None:
    with pytest.raises(NotFoundError):
        facade.course_details(999)

    with pytest.raises(NotFoundError):
        facade.add_lesson(teacher, 999, LessonCreate(title="Lesson"))


def test_lesson_progress_without_lessons_is_zero(facade: PlatformFacade, teacher, student) -> None:
    course = facade.create_course(teacher, CourseCreate(title="Empty"))
    assert facade.courses.progress_pct(student, course.id) == 0.0


def test_member_guard_allows_enrolled_student_and_course_owner(
    facade: PlatformFacade, teacher, student
) -> None:
    course = facade.create_course(teacher, CourseCreate(title="Chemistry"))
    facade.courses.assert_enrolled(teacher, course.id)
    with pytest.raises(ForbiddenError):
        facade.courses.assert_enrolled(student, course.id)
    facade.enroll(student, course.id)
    facade.courses.assert_enrolled(student, course.id)
