"""Forum threads, peer answers and the course chat."""

from fastapi import APIRouter, Depends, status

from app.api.deps import get_current_user, get_facade
from app.models import User
from app.schemas import AcceptIn, ChatIn, ChatOut, PostIn, PostOut, ThreadCreate, ThreadOut
from app.services.facade import PlatformFacade

router = APIRouter(prefix="", tags=["forum"])


@router.post(
    "/courses/{course_id}/threads", response_model=ThreadOut, status_code=status.HTTP_201_CREATED
)
def create_thread(
    course_id: int,
    payload: ThreadCreate,
    user: User = Depends(get_current_user),
    facade: PlatformFacade = Depends(get_facade),
) -> ThreadOut:
    return facade.create_thread(user, course_id, payload)


@router.get("/courses/{course_id}/threads", response_model=list[ThreadOut])
def threads(
    course_id: int,
    _: User = Depends(get_current_user),
    facade: PlatformFacade = Depends(get_facade),
) -> list[ThreadOut]:
    return facade.threads(course_id)


@router.get("/threads/{thread_id}", response_model=ThreadOut)
def thread(
    thread_id: int,
    _: User = Depends(get_current_user),
    facade: PlatformFacade = Depends(get_facade),
) -> ThreadOut:
    return facade.thread_out(thread_id)


@router.post("/threads/{thread_id}/posts", response_model=PostOut)
def reply(
    thread_id: int,
    payload: PostIn,
    user: User = Depends(get_current_user),
    facade: PlatformFacade = Depends(get_facade),
) -> PostOut:
    return facade.reply(user, thread_id, payload)


@router.post("/threads/{thread_id}/accept", response_model=PostOut)
def accept(
    thread_id: int,
    payload: AcceptIn,
    user: User = Depends(get_current_user),
    facade: PlatformFacade = Depends(get_facade),
) -> PostOut:
    return facade.accept_answer(user, thread_id, payload)


@router.post("/courses/{course_id}/chat", response_model=ChatOut)
def chat(
    course_id: int,
    payload: ChatIn,
    user: User = Depends(get_current_user),
    facade: PlatformFacade = Depends(get_facade),
) -> ChatOut:
    return facade.chat(user, course_id, payload)


@router.get("/courses/{course_id}/chat", response_model=list[ChatOut])
def messages(
    course_id: int,
    limit: int = 50,
    user: User = Depends(get_current_user),
    facade: PlatformFacade = Depends(get_facade),
) -> list[ChatOut]:
    return facade.messages(user, course_id, limit)
