from __future__ import annotations

from fastapi import APIRouter, Depends

from ....api.dependencies import get_auth_service, get_current_user
from ....schemas.users import UserProfileUpdate, UserRead
from ....services.auth import AuthService


router = APIRouter()


@router.put("/me", response_model=UserRead)
def update_profile(
    payload: UserProfileUpdate,
    current_user: dict = Depends(get_current_user),
    auth_service: AuthService = Depends(get_auth_service),
) -> UserRead:
    return auth_service.update_profile(current_user, payload)
