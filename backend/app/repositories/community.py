"""Repositories for the discussion forum and course chat."""

from sqlalchemy import select

from app.models import ChatMessage, ForumPost, ForumThread
from app.repositories.base import BaseRepository


class ForumThreadRepository(BaseRepository[ForumThread]):
    model = ForumThread

    def by_course(self, course_id: int) -> list[ForumThread]:
        statement = (
            select(ForumThread)
            .where(ForumThread.course_id == course_id)
            .order_by(ForumThread.created_at.desc(), ForumThread.id.desc())
        )
        return list(self.session.scalars(statement).all())


class ForumPostRepository(BaseRepository[ForumPost]):
    model = ForumPost

    def by_thread(self, thread_id: int) -> list[ForumPost]:
        statement = (
            select(ForumPost)
            .where(ForumPost.thread_id == thread_id)
            .order_by(ForumPost.created_at, ForumPost.id)
        )
        return list(self.session.scalars(statement).all())


class ChatMessageRepository(BaseRepository[ChatMessage]):
    model = ChatMessage

    def recent(self, course_id: int, limit: int) -> list[ChatMessage]:
        statement = (
            select(ChatMessage)
            .where(ChatMessage.course_id == course_id)
            .order_by(ChatMessage.id.desc())
            .limit(limit)
        )
        return list(reversed(self.session.scalars(statement).all()))
