"""Repositories for assignments and student submissions."""

from datetime import datetime

from sqlalchemy import select

from app.models import Assignment, Submission
from app.repositories.base import BaseRepository


class AssignmentRepository(BaseRepository[Assignment]):
    model = Assignment

    def by_course(self, course_id: int) -> list[Assignment]:
        statement = (
            select(Assignment)
            .where(Assignment.course_id == course_id)
            .order_by(Assignment.deadline, Assignment.id)
        )
        return list(self.session.scalars(statement).all())

    def overdue(self, now: datetime) -> list[Assignment]:
        return list(self.session.scalars(select(Assignment).where(Assignment.deadline < now)).all())


class SubmissionRepository(BaseRepository[Submission]):
    model = Submission

    def get_pair(self, assignment_id: int, student_id: int) -> Submission | None:
        statement = select(Submission).where(
            Submission.assignment_id == assignment_id,
            Submission.student_id == student_id,
        )
        return self.session.scalar(statement)

    def by_assignment(self, assignment_id: int) -> list[Submission]:
        return self.find_by(assignment_id=assignment_id)

    def by_student(self, student_id: int) -> list[Submission]:
        return self.find_by(student_id=student_id)

    def missing_for(self, assignment_id: int, student_ids: list[int]) -> list[int]:
        submitted = {
            row[0]
            for row in self.session.query(Submission.student_id)
            .filter(
                Submission.assignment_id == assignment_id,
                Submission.student_id.in_(student_ids),
            )
            .all()
        }
        return [student_id for student_id in student_ids if student_id not in submitted]
