"""Discussion threads, peer help and the course chat."""

from app.errors import ForbiddenError, NotFoundError
from app.models import ChatMessage, ForumPost, ForumThread, User
from app.repositories.unit_of_work import UnitOfWork
from app.schemas import AcceptIn, ChatIn, PostIn, ThreadCreate
from app.services.courses import CourseService


class ForumService:
    def __init__(self, uow: UnitOfWork, courses: CourseService) -> None:
        self.uow = uow
        self.courses = courses

    def require_thread(self, thread_id: int) -> ForumThread:
        thread = self.uow.threads.get(thread_id)
        if thread is None:
            raise NotFoundError()
        return thread

    def create_thread(self, user: User, course_id: int, data: ThreadCreate) -> ForumThread:
        self.courses.assert_enrolled(user, course_id)
        return self.uow.threads.add(
            ForumThread(
                course_id=course_id,
                lesson_id=data.lesson_id,
                author_id=user.id,
                title=data.title.strip(),
            )
        )
        # The first message is stored as a regular post by the caller.

    def threads(self, course_id: int) -> list[ForumThread]:
        self.courses.require_course(course_id)
        return self.uow.threads.by_course(course_id)

    def posts(self, thread_id: int) -> list[ForumPost]:
        return self.uow.posts.by_thread(thread_id)

    def reply(self, user: User, thread_id: int, data: PostIn) -> ForumPost:
        thread = self.require_thread(thread_id)
        self.courses.assert_enrolled(user, thread.course_id)
        post = self.uow.posts.add(
            ForumPost(thread_id=thread.id, author_id=user.id, content=data.content)
        )
        self.uow.activities.log(
            user.id, "forum_post", course_id=thread.course_id, topic=thread.title
        )
        return post

    def accept_answer(self, user: User, thread_id: int, data: AcceptIn) -> ForumPost:
        """Accept a peer answer; only the course teacher or thread author may do so."""
        thread = self.require_thread(thread_id)
        post = self.uow.posts.get(data.post_id)
        if post is None or post.thread_id != thread.id:
            raise NotFoundError()
        course = self.courses.require_course(thread.course_id)
        is_owner = user.id == course.teacher_id or user.role == "admin"
        if not (is_owner or user.id == thread.author_id):
            raise ForbiddenError()
        if post.author_id == user.id:
            raise ForbiddenError("Нельзя отметить собственный ответ как лучший.")
        post.is_accepted = True
        thread.solved = True
        return post

    def chat(self, user: User, course_id: int, data: ChatIn) -> ChatMessage:
        self.courses.assert_enrolled(user, course_id)
        message = self.uow.messages.add(
            ChatMessage(course_id=course_id, author_id=user.id, content=data.content)
        )
        self.uow.activities.log(user.id, "chat_message", course_id=course_id)
        return message

    def messages(self, user: User, course_id: int, limit: int) -> list[ChatMessage]:
        self.courses.assert_enrolled(user, course_id)
        return self.uow.messages.recent(course_id, limit)
