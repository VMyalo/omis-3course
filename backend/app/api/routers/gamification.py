"""Rating, XP and badges."""

from fastapi import APIRouter, Depends

from app.api.deps import get_current_user, get_facade
from app.models import User
from app.schemas import BadgeOut, GamificationOut
from app.services.facade import PlatformFacade

router = APIRouter(prefix="/gamification", tags=["gamification"])


@router.get("/me", response_model=GamificationOut)
def my_gamification(
    user: User = Depends(get_current_user), facade: PlatformFacade = Depends(get_facade)
) -> GamificationOut:
    return facade.gamification_for(user)


@router.get("/badges", response_model=list[BadgeOut])
def badges(
    _: User = Depends(get_current_user), facade: PlatformFacade = Depends(get_facade)
) -> list[BadgeOut]:
    return facade.badges()
