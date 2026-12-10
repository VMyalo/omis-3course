"""In-app notifications."""

from fastapi import APIRouter, Depends

from app.api.deps import get_current_user, get_facade
from app.models import User
from app.schemas import NotificationOut
from app.services.facade import PlatformFacade

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("", response_model=list[NotificationOut])
def notifications(
    user: User = Depends(get_current_user), facade: PlatformFacade = Depends(get_facade)
) -> list[NotificationOut]:
    return facade.user_notifications(user)


@router.post("/{notification_id}/read", response_model=NotificationOut)
def read(
    notification_id: int,
    user: User = Depends(get_current_user),
    facade: PlatformFacade = Depends(get_facade),
) -> NotificationOut:
    return facade.read_notification(user, notification_id)
