"""Request and response DTOs (the API contract)."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class UserOut(ORMModel):
    id: int
    email: str
    full_name: str
    role: str
    xp: int
    group: str | None = None
    created_at: datetime


class RegisterIn(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    full_name: str = Field(min_length=2, max_length=255)
    password: str = Field(min_length=8, max_length=128)
    role: Literal["student", "teacher"] = "student"
    group: str | None = None


class LoginOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class CourseCreate(BaseModel):
    title: str = Field(min_length=2, max_length=255)
    description: str = Field(default="", max_length=5000)
    category: str | None = None


class CourseUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=255)
    description: str | None = Field(default=None, max_length=5000)
    category: str | None = None


class LessonOut(ORMModel):
    id: int
    title: str
    content: str
    content_type: str
    duration_minutes: int
    position: int
    interaction_prompt: str | None = None
    interaction_options: list[str] | None = None
    interaction_correct: str | None = None


class ModuleOut(ORMModel):
    id: int
    course_id: int
    title: str
    position: int
    lessons: list[LessonOut] = Field(default_factory=list)


class CourseOut(ORMModel):
    id: int
    title: str
    description: str
    category: str | None
    teacher_id: int
    teacher_name: str | None = None
    created_at: datetime
    modules: list[ModuleOut] = Field(default_factory=list)


class ModuleCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    position: int = 0


class ModuleUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    position: int | None = None


class LessonCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    content: str = Field(default="")
    content_type: str = "text"
    duration_minutes: int = Field(default=5, ge=0)
    position: int = 0
    interaction_prompt: str | None = None
    interaction_options: list[str] | None = None
    interaction_correct: str | None = None


class LessonUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    content: str | None = None
    content_type: str | None = None
    duration_minutes: int | None = Field(default=None, ge=0)
    position: int | None = None
    interaction_prompt: str | None = None
    interaction_options: list[str] | None = None
    interaction_correct: str | None = None


class EnrollmentOut(ORMModel):
    id: int
    user_id: int
    course_id: int
    enrolled_at: datetime


class LessonCompleteIn(BaseModel):
    choice_answer: str | None = None
    seconds_spent: int = Field(default=0, ge=0)


class LessonResult(BaseModel):
    xp_earned: int
    correct: bool | None
    progress_pct: float


QuestionType = Literal["single_choice", "text", "matching"]


class QuestionIn(BaseModel):
    type: QuestionType
    prompt: str = Field(min_length=1)
    options: list[str] | None = None
    correct_answer: Any
    points: int = Field(default=1, ge=1)
    topic: str | None = None


class TestCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    topic: str = Field(min_length=1, max_length=100)
    passing_score: int = Field(default=60, ge=0, le=100)
    questions: list[QuestionIn] = Field(min_length=1)


class QuestionOut(ORMModel):
    id: int
    type: str
    prompt: str
    options: list[str] | None = None
    points: int
    topic: str | None = None
    correct_answer: Any = None


class TestOut(ORMModel):
    id: int
    course_id: int
    title: str
    topic: str
    passing_score: int
    created_at: datetime
    questions: list[QuestionOut] = Field(default_factory=list)


class TestSubmitIn(BaseModel):
    answers: dict[str, Any] = Field(default_factory=dict)


class QuestionResult(BaseModel):
    question_id: int
    prompt: str
    earned: float
    max: int
    correct: bool


class TestResult(BaseModel):
    score: float
    max_score: int
    passed: bool
    earned_xp: int
    per_question: list[QuestionResult]


class AssignmentCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    description: str = Field(default="")
    deadline: datetime
    max_score: int = Field(default=100, ge=1)


class AssignmentOut(ORMModel):
    id: int
    course_id: int
    title: str
    description: str
    deadline: datetime
    max_score: int
    created_at: datetime


class SubmissionIn(BaseModel):
    content: str = Field(min_length=1)


class SubmissionOut(ORMModel):
    id: int
    assignment_id: int
    student_id: int
    student_name: str | None = None
    content: str
    submitted_at: datetime
    is_late: bool
    score: int | None = None
    feedback: str | None = None
    graded_at: datetime | None = None


class GradeIn(BaseModel):
    score: int = Field(ge=0)
    feedback: str | None = None


class ThreadCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    content: str = Field(min_length=1)
    lesson_id: int | None = None


class PostIn(BaseModel):
    content: str = Field(min_length=1)


class AcceptIn(BaseModel):
    post_id: int


class PostOut(ORMModel):
    id: int
    thread_id: int
    author_id: int
    author_name: str | None = None
    content: str
    is_accepted: bool
    created_at: datetime


class ThreadOut(ORMModel):
    id: int
    course_id: int
    title: str
    author_id: int
    author_name: str | None = None
    solved: bool
    created_at: datetime
    posts: list[PostOut] = Field(default_factory=list)


class ChatIn(BaseModel):
    content: str = Field(min_length=1)


class ChatOut(ORMModel):
    id: int
    course_id: int
    author_id: int
    author_name: str | None = None
    content: str
    created_at: datetime


class BadgeOut(ORMModel):
    id: int
    code: str
    name: str
    description: str
    icon: str


class GamificationOut(BaseModel):
    xp: int
    rank: int
    badges: list[BadgeOut]


class ErrorTopicOut(BaseModel):
    topic: str
    count: int


class ReportOut(BaseModel):
    course_id: int | None
    group: str | None
    students_count: int
    average_grade: float
    assignment_completion_pct: float
    course_completion_pct: float
    engagement_minutes: float
    discussion_activity: int
    error_topics: list[ErrorTopicOut]
    suggestion: str | None


class NotificationOut(ORMModel):
    id: int
    title: str
    message: str
    is_read: bool
    created_at: datetime


class CountOut(BaseModel):
    notified: int
