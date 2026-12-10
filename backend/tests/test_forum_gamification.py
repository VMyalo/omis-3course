"""Forum peer-help flow, chat and gamification."""

import pytest

from app.errors import ForbiddenError, NotFoundError
from app.schemas import AcceptIn, ChatIn, CourseCreate, PostIn, ThreadCreate
from app.services.facade import PlatformFacade
from tests.conftest import register_user


@pytest.fixture
def teacher(facade: PlatformFacade):
    return register_user(facade, role="teacher", email="teacher@example.com")


@pytest.fixture
def student(facade: PlatformFacade):
    return register_user(facade, email="student@example.com")


@pytest.fixture
def helper(facade: PlatformFacade):
    return register_user(facade, email="helper@example.com", group="IV-1")


@pytest.fixture
def course_id(facade: PlatformFacade, teacher) -> int:
    return facade.create_course(teacher, CourseCreate(title="Math")).id


def test_thread_first_post_reply_and_accepted_answer_rewards_helper(
    facade: PlatformFacade, student, helper, teacher, course_id: int
) -> None:
    facade.enroll(student, course_id)
    facade.enroll(helper, course_id)

    thread = facade.create_thread(
        student, course_id, ThreadCreate(title="Help with integrals", content="I am stuck")
    )
    assert len(thread.posts) == 1
    assert thread.posts[0].content == "I am stuck"
    assert facade.threads(course_id)[0].id == thread.id
    assert facade.thread_out(thread.id).id == thread.id

    answer = facade.reply(helper, thread.id, PostIn(content="Use substitution"))
    accepted = facade.accept_answer(teacher, thread.id, AcceptIn(post_id=answer.id))
    assert accepted.is_accepted is True
    assert facade.thread_out(thread.id).solved is True
    assert helper.xp == 10
    assert "problem_solver" in {badge.code for badge in facade.gamification.badges_of(helper)}
    assert any(note.title == "Новый бейдж" for note in facade.notifications.for_user(helper.id))

    # Idempotent: accepting twice does not grant another badge.
    assert facade.gamification.award_badge(helper, "problem_solver") is None


def test_thread_author_cannot_accept_own_answer(
    facade: PlatformFacade, student, course_id: int
) -> None:
    facade.enroll(student, course_id)
    thread = facade.create_thread(student, course_id, ThreadCreate(title="Q", content="Text"))
    own_post = thread.posts[0]

    with pytest.raises(ForbiddenError):
        facade.accept_answer(student, thread.id, AcceptIn(post_id=own_post.id))


def test_thread_permissions_and_missing_resources(
    facade: PlatformFacade, student, course_id: int
) -> None:
    with pytest.raises(NotFoundError):
        facade.forum.require_thread(999)

    with pytest.raises(ForbiddenError):
        facade.create_thread(student, course_id, ThreadCreate(title="Q", content="No enrolment"))

    with pytest.raises(NotFoundError):
        facade.accept_answer(student, 999, AcceptIn(post_id=1))

    admin = facade.uow.users.get_by_email(facade.settings.admin_email)
    assert admin is not None
    thread = facade.create_thread(admin, course_id, ThreadCreate(title="By admin", content="Body"))
    with pytest.raises(NotFoundError):
        facade.accept_answer(student, thread.id, AcceptIn(post_id=999))


def test_chat_requires_membership_and_returns_recent_order(
    facade: PlatformFacade, student, course_id: int
) -> None:
    facade.enroll(student, course_id)
    facade.chat(student, course_id, ChatIn(content="first"))
    facade.chat(student, course_id, ChatIn(content="second"))

    messages = facade.messages(student, course_id, limit=10)
    assert [message.content for message in messages] == ["first", "second"]
    assert len(facade.messages(student, course_id, limit=1)) == 1

    outsider = register_user(facade, email="outsider@example.com")
    with pytest.raises(ForbiddenError):
        facade.chat(outsider, course_id, ChatIn(content="hello"))


def test_leaderboard_and_badge_catalogue(facade: PlatformFacade, student, helper) -> None:
    facade.gamification.award_xp(student, 40, "test")
    facade.gamification.award_xp(helper, 10, "test")

    board = facade.leaderboard()
    assert board[0].id == student.id
    assert facade.gamification.rank_of(student) == 1
    assert facade.gamification.rank_of(helper) == 2
    assert facade.gamification.award_xp(student, -5, "ignored") == 0
    assert {badge.code for badge in facade.badges()} >= {
        "first_step",
        "test_master",
        "problem_solver",
        "perfect_work",
    }
    gamification = facade.gamification_for(student)
    assert gamification.xp == 40
    assert gamification.rank == 1
