"""Assignments, submissions and teacher grading."""

from datetime import UTC, datetime

from app.errors import (
    AlreadyExistsError,
    AlreadyGradedError,
    InvalidGradeError,
    NotFoundError,
)
from app.models import Assignment, Course, Notification, Submission, User
from app.repositories.unit_of_work import UnitOfWork
from app.schemas import AssignmentCreate, GradeIn
from app.services.courses import CourseService


class AssignmentService:
    def __init__(self, uow: UnitOfWork, courses: CourseService) -> None:
        self.uow = uow
        self.courses = courses

    def require_assignment(self, assignment_id: int) -> Assignment:
        assignment = self.uow.assignments.get(assignment_id)
        if assignment is None:
            raise NotFoundError()
        return assignment

    def require_submission(self, submission_id: int) -> Submission:
        submission = self.uow.submissions.get(submission_id)
        if submission is None:
            raise NotFoundError()
        return submission

    def course_of(self, assignment: Assignment) -> Course:
        return self.courses.require_course(assignment.course_id)

    def create(self, teacher: User, course_id: int, data: AssignmentCreate) -> Assignment:
        course = self.courses.require_course(course_id)
        self.courses.assert_owns(teacher, course)
        return self.uow.assignments.add(
            Assignment(
                course_id=course.id,
                title=data.title.strip(),
                description=data.description,
                deadline=data.deadline,
                max_score=data.max_score,
            )
        )

    def submit(
        self, student: User, assignment_id: int, content: str, now: datetime | None = None
    ) -> Submission:
        assignment = self.require_assignment(assignment_id)
        self.courses.assert_enrolled(student, assignment.course_id)
        if self.uow.submissions.get_pair(assignment.id, student.id) is not None:
            raise AlreadyExistsError()
        submitted_at = now or datetime.now(UTC).replace(tzinfo=None)
        return self.uow.submissions.add(
            Submission(
                assignment_id=assignment.id,
                student_id=student.id,
                content=content,
                submitted_at=submitted_at,
                is_late=submitted_at > assignment.deadline,
            )
        )

    def grade(self, teacher: User, submission_id: int, data: GradeIn) -> Submission:
        submission = self.require_submission(submission_id)
        assignment = self.require_assignment(submission.assignment_id)
        course = self.course_of(assignment)
        self.courses.assert_owns(teacher, course)
        if submission.score is not None:
            raise AlreadyGradedError()
        if data.score > assignment.max_score:
            raise InvalidGradeError(f"Оценка не может превышать {assignment.max_score}")
        submission.score = data.score
        submission.feedback = data.feedback
        submission.graded_at = datetime.now(UTC).replace(tzinfo=None)
        return submission

    def submissions_of_course(self, teacher: User, course_id: int) -> list[Submission]:
        course = self.courses.require_course(course_id)
        self.courses.assert_owns(teacher, course)
        assignments = self.uow.assignments.by_course(course.id)
        result: list[Submission] = []
        for assignment in assignments:
            result.extend(self.uow.submissions.by_assignment(assignment.id))
        return result

    def mine(self, student: User) -> list[Submission]:
        return self.uow.submissions.by_student(student.id)

    def pending_review(self, teacher: User) -> list[Submission]:
        courses = self.uow.courses.by_teacher(teacher.id)
        result: list[Submission] = []
        for course in courses:
            for submission in self.submissions_of_course(teacher, course.id):
                if submission.score is None:
                    result.append(submission)
        return result

    def notify_overdue(self, teacher: User, now: datetime | None = None) -> int:
        self.courses.require_teacher(teacher)
        moment = now or datetime.now(UTC).replace(tzinfo=None)
        notified = 0
        for assignment in self.uow.assignments.overdue(moment):
            course = self.course_of(assignment)
            if teacher.role != "admin" and course.teacher_id != teacher.id:
                continue
            missing = self.uow.submissions.missing_for(
                assignment.id, self.uow.enrollments.student_ids(course.id)
            )
            for student_id in missing:
                message = f"Задание «{assignment.title}» просрочено."
                if self.uow.notifications.has_message(student_id, message):
                    continue
                self.uow.notifications.add(
                    Notification(
                        user_id=student_id,
                        title="Просроченное задание",
                        message=message,
                    )
                )
                notified += 1
        return notified

    def course_of_submission(self, submission: Submission) -> Course:
        assignment = self.require_assignment(submission.assignment_id)
        return self.course_of(assignment)
