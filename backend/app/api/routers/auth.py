"""Authentication endpoints."""

from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm

from app.api.deps import current_user_out, get_facade
from app.schemas import LoginOut, RegisterIn, UserOut
from app.services.facade import PlatformFacade

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserOut, status_code=201)
def register(payload: RegisterIn, facade: PlatformFacade = Depends(get_facade)) -> UserOut:
    return facade.register(payload)


@router.post("/login", response_model=LoginOut)
def login(
    form: OAuth2PasswordRequestForm = Depends(),
    facade: PlatformFacade = Depends(get_facade),
) -> LoginOut:
    return facade.login(form.username, form.password)


@router.get("/me", response_model=UserOut)
def me(user: UserOut = Depends(current_user_out)) -> UserOut:
    return user
