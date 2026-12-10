"""Manual dependency wiring for FastAPI (no DI container)."""

from collections.abc import Callable, Iterator

from fastapi import Depends, Request
from fastapi.security import OAuth2PasswordBearer

from app.errors import ForbiddenError, InvalidCredentialsError
from app.models import User
from app.repositories.unit_of_work import UnitOfWork
from app.schemas import UserOut
from app.services.facade import PlatformFacade

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login", auto_error=False)


def get_facade(request: Request) -> Iterator[PlatformFacade]:
    """One facade, one unit of work and one DB transaction per request."""
    database = request.app.state.database
    with database.scope() as session:
        yield PlatformFacade(UnitOfWork(session), request.app.state.settings)


def get_current_user(
    facade: PlatformFacade = Depends(get_facade),
    token: str | None = Depends(oauth2_scheme),
) -> User:
    if not token:
        raise InvalidCredentialsError()
    return facade.current_user(token)


def require_roles(*roles: str) -> Callable[..., User]:
    """Role guard. Administrators pass every guard."""

    def guard(user: User = Depends(get_current_user)) -> User:
        if user.role != "admin" and user.role not in roles:
            raise ForbiddenError()
        return user

    return guard


def current_user_out(user: User = Depends(get_current_user)) -> UserOut:
    return UserOut.model_validate(user)


student_only = require_roles("student")
teacher_only = require_roles("teacher")
course_member = require_roles("student", "teacher")
