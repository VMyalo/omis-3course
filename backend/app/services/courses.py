"""Course, module and lesson management."""

from app.errors import AlreadyEnrolledError, ForbiddenError, NotFoundError
from app.models import Course, Enrollment, Lesson, Module, User
from app.repositories.unit_of_work import UnitOfWork
from app.schemas import CourseCreate, CourseUpdate, LessonCreate, LessonUpdate, ModuleCreate, ModuleUpdate


class CourseService:
    def __init__(self, uow: UnitOfWork) -> None:
        self.uow = uow

    def require_course(self, course_id: int) -> Course:
        course = self.uow.courses.get(course_id)
        if course is None:
            raise NotFoundError()
        return course

    def require_lesson(self, lesson_id: int) -> Lesson:
        lesson = self.uow.lessons.get(lesson_id)
        if lesson is None:
            raise NotFoundError()
        return lesson

    @staticmethod
    def require_teacher(user: User) -> None:
        if user.role not in {"teacher", "admin"}:
            raise ForbiddenError()

    def assert_owns(self, user: User, course: Course) -> None:
        self.require_teacher(user)
        if user.role != "admin" and course.teacher_id != user.id:
            raise ForbiddenError()

    def create(self, teacher: User, data: CourseCreate) -> Course:
        self.require_teacher(teacher)
        return self.uow.courses.add(
            Course(
                title=data.title.strip(),
                description=data.description,
                category=data.category,
                teacher_id=teacher.id,
            )
        )

    def all(self) -> list[Course]:
        return self.uow.courses.all()

    def enrolled(self, student: User) -> list[Course]:
        enrollments = self.uow.enrollments.for_user(student.id)
        return [
            course
            for enrollment in enrollments
            if (course := self.uow.courses.get(enrollment.course_id)) is not None
        ]

    def enroll(self, student: User, course_id: int) -> Enrollment:
        course = self.require_course(course_id)
        if self.uow.enrollments.get_pair(student.id, course.id) is not None:
            raise AlreadyEnrolledError()
        return self.uow.enrollments.add(Enrollment(user_id=student.id, course_id=course.id))

    def assert_enrolled(self, user: User, course_id: int) -> None:
        if user.role == "admin":
            return
        if self.uow.enrollments.get_pair(user.id, course_id) is None and (
            self.require_course(course_id).teacher_id != user.id
        ):
            raise ForbiddenError()

    def add_module(self, teacher: User, course_id: int, data: ModuleCreate) -> Module:
        course = self.require_course(course_id)
        self.assert_owns(teacher, course)
        return self.uow.modules.add(
            Module(course_id=course.id, title=data.title.strip(), position=data.position)
        )

    def add_lesson(self, teacher: User, module_id: int, data: LessonCreate) -> Lesson:
        module = self.uow.modules.get(module_id)
        if module is None:
            raise NotFoundError()
        course = self.require_course(module.course_id)
        self.assert_owns(teacher, course)
        return self.uow.lessons.add(
            Lesson(
                module_id=module.id,
                title=data.title.strip(),
                content=data.content,
                content_type=data.content_type,
                duration_minutes=data.duration_minutes,
                position=data.position,
                interaction_prompt=data.interaction_prompt,
                interaction_options=data.interaction_options,
                interaction_correct=data.interaction_correct,
            )
        )

    def lessons(self, course_id: int) -> list[Lesson]:
        self.require_course(course_id)
        return self.uow.lessons.by_course(course_id)

    def modules(self, course_id: int) -> list[Module]:
        self.require_course(course_id)
        return self.uow.modules.by_course(course_id)

    def progress_pct(self, student: User, course_id: int) -> float:
        total = self.uow.lessons.count_for_course(course_id)
        if total == 0:
            return 0.0
        done = self.uow.lesson_progress.completed_count(student.id, course_id)
        return round(done / total * 100, 2)

    def update_course(self, teacher: User, course_id: int, data: CourseUpdate) -> Course:
        course = self.require_course(course_id)
        self.assert_owns(teacher, course)
        if data.title is not None:
            course.title = data.title.strip()
        if data.description is not None:
            course.description = data.description
        if data.category is not None:
            course.category = data.category
        return course

    def delete_course(self, teacher: User, course_id: int) -> None:
        course = self.require_course(course_id)
        self.assert_owns(teacher, course)
        # remove dependent records in a safe order for SQLite
        for module in self.uow.modules.by_course(course_id):
            for lesson in self.uow.lessons.by_module(module.id):
                for progress in self.uow.lesson_progress.find_by(lesson_id=lesson.id):
                    self.uow.lesson_progress.delete(progress)
                self.uow.lessons.delete(lesson)
            self.uow.modules.delete(module)
        for test in self.uow.tests.by_course(course_id):
            for attempt in self.uow.attempts.find_by(test_id=test.id):
                self.uow.attempts.delete(attempt)
            for question in self.uow.questions.by_test(test.id):
                self.uow.questions.delete(question)
            self.uow.tests.delete(test)
        for assignment in self.uow.assignments.by_course(course_id):
            for sub in self.uow.submissions.find_by(assignment_id=assignment.id):
                self.uow.submissions.delete(sub)
            self.uow.assignments.delete(assignment)
        for thread in self.uow.threads.by_course(course_id):
            for post in self.uow.posts.by_thread(thread.id):
                self.uow.posts.delete(post)
            self.uow.threads.delete(thread)
        for msg in self.uow.messages.find_by(course_id=course_id):
            self.uow.messages.delete(msg)
        for enrollment in self.uow.enrollments.find_by(course_id=course_id):
            self.uow.enrollments.delete(enrollment)
        for activity in self.uow.activities.find_by(course_id=course_id):
            self.uow.activities.delete(activity)
        self.uow.courses.delete(course)

    def update_module(self, teacher: User, module_id: int, data: ModuleUpdate) -> Module:
        module = self.uow.modules.get(module_id)
        if module is None:
            raise NotFoundError()
        self.assert_owns(teacher, self.require_course(module.course_id))
        if data.title is not None:
            module.title = data.title.strip()
        if data.position is not None:
            module.position = data.position
        return module

    def delete_module(self, teacher: User, module_id: int) -> None:
        module = self.uow.modules.get(module_id)
        if module is None:
            raise NotFoundError()
        self.assert_owns(teacher, self.require_course(module.course_id))
        for lesson in self.uow.lessons.by_module(module.id):
            for progress in self.uow.lesson_progress.find_by(lesson_id=lesson.id):
                self.uow.lesson_progress.delete(progress)
            self.uow.lessons.delete(lesson)
        self.uow.modules.delete(module)

    def update_lesson(self, teacher: User, lesson_id: int, data: LessonUpdate) -> Lesson:
        lesson = self.require_lesson(lesson_id)
        module = self.uow.modules.get(lesson.module_id)
        if module is None:
            raise NotFoundError()
        self.assert_owns(teacher, self.require_course(module.course_id))
        if data.title is not None:
            lesson.title = data.title.strip()
        if data.content is not None:
            lesson.content = data.content
        if data.content_type is not None:
            lesson.content_type = data.content_type
        if data.duration_minutes is not None:
            lesson.duration_minutes = data.duration_minutes
        if data.position is not None:
            lesson.position = data.position
        if data.interaction_prompt is not None:
            lesson.interaction_prompt = data.interaction_prompt
        if data.interaction_options is not None:
            lesson.interaction_options = data.interaction_options
        if data.interaction_correct is not None:
            lesson.interaction_correct = data.interaction_correct
        return lesson

    def delete_lesson(self, teacher: User, lesson_id: int) -> None:
        lesson = self.require_lesson(lesson_id)
        module = self.uow.modules.get(lesson.module_id)
        if module is None:
            raise NotFoundError()
        self.assert_owns(teacher, self.require_course(module.course_id))
        for progress in self.uow.lesson_progress.find_by(lesson_id=lesson.id):
            self.uow.lesson_progress.delete(progress)
        self.uow.lessons.delete(lesson)
