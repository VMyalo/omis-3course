"""User profiles and the rating."""

from fastapi import APIRouter, Depends

from app.api.deps import get_current_user, get_facade
from app.schemas import UserOut
from app.services.facade import PlatformFacade

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/leaderboard", response_model=list[UserOut])
def leaderboard(
    _: object = Depends(get_current_user), facade: PlatformFacade = Depends(get_facade)
) -> list[UserOut]:
    return facade.leaderboard()


@router.get("/{user_id}", response_model=UserOut)
def user(
    user_id: int,
    _: object = Depends(get_current_user),
    facade: PlatformFacade = Depends(get_facade),
) -> UserOut:
    return facade.user_out(user_id)
