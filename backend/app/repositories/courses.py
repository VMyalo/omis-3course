"""Repositories for courses, enrolments and interactive content."""

from sqlalchemy import func, select

from app.models import Course, Enrollment, Lesson, LessonProgress, Module
from app.repositories.base import BaseRepository


class CourseRepository(BaseRepository[Course]):
    model = Course

    def by_teacher(self, teacher_id: int) -> list[Course]:
        return self.find_by(teacher_id=teacher_id)


class EnrollmentRepository(BaseRepository[Enrollment]):
    model = Enrollment

    def get_pair(self, user_id: int, course_id: int) -> Enrollment | None:
        statement = select(Enrollment).where(
            Enrollment.user_id == user_id, Enrollment.course_id == course_id
        )
        return self.session.scalar(statement)

    def for_user(self, user_id: int) -> list[Enrollment]:
        return self.find_by(user_id=user_id)

    def student_ids(self, course_id: int) -> list[int]:
        statement = select(Enrollment.user_id).where(Enrollment.course_id == course_id)
        return list(self.session.scalars(statement).all())


class ModuleRepository(BaseRepository[Module]):
    model = Module

    def by_course(self, course_id: int) -> list[Module]:
        statement = (
            select(Module).where(Module.course_id == course_id).order_by(Module.position, Module.id)
        )
        return list(self.session.scalars(statement).all())


class LessonRepository(BaseRepository[Lesson]):
    model = Lesson

    def by_module(self, module_id: int) -> list[Lesson]:
        statement = (
            select(Lesson).where(Lesson.module_id == module_id).order_by(Lesson.position, Lesson.id)
        )
        return list(self.session.scalars(statement).all())

    def by_course(self, course_id: int) -> list[Lesson]:
        statement = (
            select(Lesson)
            .join(Module, Lesson.module_id == Module.id)
            .where(Module.course_id == course_id)
            .order_by(Module.position, Lesson.position, Lesson.id)
        )
        return list(self.session.scalars(statement).all())

    def count_for_course(self, course_id: int) -> int:
        statement = (
            select(Lesson.id)
            .join(Module, Lesson.module_id == Module.id)
            .where(Module.course_id == course_id)
        )
        return len(self.session.scalars(statement).all())


class LessonProgressRepository(BaseRepository[LessonProgress]):
    model = LessonProgress

    def get_pair(self, user_id: int, lesson_id: int) -> LessonProgress | None:
        statement = select(LessonProgress).where(
            LessonProgress.user_id == user_id, LessonProgress.lesson_id == lesson_id
        )
        return self.session.scalar(statement)

    def completed_count(self, user_id: int, course_id: int) -> int:
        statement = (
            select(LessonProgress.id)
            .join(Lesson, LessonProgress.lesson_id == Lesson.id)
            .join(Module, Lesson.module_id == Module.id)
            .where(
                LessonProgress.user_id == user_id,
                Module.course_id == course_id,
            )
        )
        return len(self.session.scalars(statement).all())

    def seconds_spent(self, user_id: int, course_id: int) -> int:
        statement = (
            select(func.coalesce(func.sum(LessonProgress.seconds_spent), 0))
            .join(Lesson, LessonProgress.lesson_id == Lesson.id)
            .join(Module, Lesson.module_id == Module.id)
            .where(
                LessonProgress.user_id == user_id,
                Module.course_id == course_id,
            )
        )
        return int(self.session.scalar(statement) or 0)
