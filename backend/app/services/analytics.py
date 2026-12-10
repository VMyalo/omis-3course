"""Analytics, reporting and adaptive-learning suggestions."""

import csv
import io
from datetime import UTC, datetime, timedelta
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

from app.errors import ReportUnavailableError
from app.models import User
from app.repositories.unit_of_work import UnitOfWork
from app.schemas import ErrorTopicOut, ReportOut
from app.services.courses import CourseService

ERROR_SHARE_FOR_SUGGESTION = 0.3

_FONT_CANDIDATES = (
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    Path("/usr/share/fonts/dejavu/DejaVuSans.ttf"),
    Path("C:/Windows/Fonts/arial.ttf"),
    Path("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"),
)


def _register_font() -> str:
    for name in ("DejaVuSans", "ArialUnicode"):
        if name in pdfmetrics.getRegisteredFontNames():
            return name
    for candidate in _FONT_CANDIDATES:
        if candidate.exists():
            font_name = "DejaVuSans"
            pdfmetrics.registerFont(TTFont(font_name, str(candidate)))
            return font_name
    return "Helvetica"


class AnalyticsService:
    def __init__(self, uow: UnitOfWork, courses: CourseService) -> None:
        self.uow = uow
        self.courses = courses

    def course_report(self, course_id: int, period_days: int) -> ReportOut:
        self.courses.require_course(course_id)
        student_ids = self.uow.enrollments.student_ids(course_id)
        if not student_ids:
            raise ReportUnavailableError()
        return self._build(student_ids, course_id, period_days)

    def group_report(self, group: str, period_days: int) -> ReportOut:
        students = self.uow.users.by_group(group)
        if not students:
            raise ReportUnavailableError()
        return self._build([student.id for student in students], None, period_days)

    def _build(self, student_ids: list[int], course_id: int | None, period_days: int) -> ReportOut:
        since = datetime.now(UTC).replace(tzinfo=None) - timedelta(days=period_days)
        students = self.uow.users.by_ids(student_ids)
        student_set = set(student_ids)
        total_lessons = self.uow.lessons.count_for_course(course_id) if course_id is not None else 0

        if course_id is not None:
            assignments = self.uow.assignments.by_course(course_id)
            tests = self.uow.tests.by_course(course_id)
            attempts = [
                attempt
                for test in tests
                for attempt in self.uow.attempts.for_test(test.id)
                if attempt.user_id in student_set
            ]
            submissions = [
                submission
                for assignment in assignments
                for submission in self.uow.submissions.by_assignment(assignment.id)
                if submission.student_id in student_set
            ]
        else:
            assignments = [
                assignment
                for course in self.uow.courses.all()
                for assignment in self.uow.assignments.by_course(course.id)
            ]
            attempts = [
                attempt
                for student in students
                for attempt in self.uow.attempts.for_user(student.id)
            ]
            submissions = [
                submission
                for student in students
                for submission in self.uow.submissions.by_student(student.id)
            ]

        grades = [attempt.score for attempt in attempts]
        grades += [
            submission.score / assignment.max_score * 100
            for submission in submissions
            if submission.score is not None
            for assignment in [self.uow.assignments.get(submission.assignment_id)]
            if assignment is not None
        ]

        completion = [
            self.uow.lesson_progress.completed_count(student.id, course_id) / total_lessons * 100
            for student in students
            if total_lessons and course_id is not None
        ]

        engagement = self.uow.activities.engagement_seconds(student_ids, course_id, since) / 60

        topics = self.uow.activities.error_topics(course_id, since) if course_id is not None else []
        attempts_count = len(attempts)
        suggestion = None
        for topic, count in topics:
            if attempts_count and count / attempts_count >= ERROR_SHARE_FOR_SUGGESTION:
                suggestion = (
                    f"{count / attempts_count:.0%} попыток ошибок приходится на тему "
                    f"«{topic}». Рекомендуется добавить разбор этой темы в расписание."
                )
                break

        return ReportOut(
            course_id=course_id,
            group=None if course_id is not None else self._group_of(students),
            students_count=len(students),
            average_grade=round(sum(grades) / len(grades), 2) if grades else 0.0,
            assignment_completion_pct=(
                round(
                    len(submissions) / (len(assignments) * len(students)) * 100,
                    2,
                )
                if assignments and students
                else 0.0
            ),
            course_completion_pct=(
                round(sum(completion) / len(completion), 2) if completion else 0.0
            ),
            engagement_minutes=round(engagement, 2),
            discussion_activity=self.uow.activities.discussion_count(student_ids, course_id),
            error_topics=[ErrorTopicOut(topic=topic, count=count) for topic, count in topics],
            suggestion=suggestion,
        )

    @staticmethod
    def _group_of(students: list[User]) -> str | None:
        groups = {student.group for student in students if student.group}
        return ", ".join(sorted(groups)) or None

    def export_csv(self, report: ReportOut, title: str = "Отчёт") -> str:
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow([title])
        writer.writerow(["Показатель", "Значение"])
        for label, value in (
            ("Курс", report.course_id or "Группа"),
            ("Студентов", report.students_count),
            ("Средний балл", report.average_grade),
            ("Выполнение заданий, %", report.assignment_completion_pct),
            ("Завершение курса, %", report.course_completion_pct),
            ("Вовлечённость, минут", report.engagement_minutes),
            ("Сообщений в discussion/чате", report.discussion_activity),
        ):
            writer.writerow([label, value])
        writer.writerow([])
        writer.writerow(["Тема ошибок", "Количество"])
        for item in report.error_topics:
            writer.writerow([item.topic, item.count])
        if report.suggestion:
            writer.writerow([])
            writer.writerow(["Рекомендация", report.suggestion])
        return buffer.getvalue()

    def export_pdf(self, report: ReportOut, title: str = "Отчёт по успеваемости") -> bytes:
        buffer = io.BytesIO()
        pdf = canvas.Canvas(buffer, pagesize=A4)
        _, height = A4
        font_name = _register_font()
        pdf.setTitle(title)
        pdf.setFont(font_name, 16)
        pdf.drawString(50, height - 60, title)
        pdf.setFont(font_name, 11)
        lines = [
            f"Объект: курс {report.course_id}" if report.course_id else f"Группа: {report.group}",
            f"Студентов: {report.students_count}",
            f"Средний балл: {report.average_grade}",
            f"Выполнение заданий: {report.assignment_completion_pct}%",
            f"Завершение курса: {report.course_completion_pct}%",
            f"Вовлечённость: {report.engagement_minutes} мин.",
            f"Сообщений в форуме и чате: {report.discussion_activity}",
            "Ошибки по темам:",
        ]
        lines += [f"  {item.topic}: {item.count}" for item in report.error_topics]
        if report.suggestion:
            lines += ["", f"Рекомендация: {report.suggestion}"]
        y = height - 90
        for line in lines:
            pdf.drawString(50, y, line[:95])
            y -= 20
            if y < 50:
                pdf.showPage()
                pdf.setFont(font_name, 11)
                y = height - 50
        pdf.save()
        return buffer.getvalue()
