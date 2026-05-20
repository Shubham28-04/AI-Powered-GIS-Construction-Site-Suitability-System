from __future__ import annotations

from fastapi import APIRouter, Depends

from ....api.dependencies import get_auth_service, get_current_user
from ....schemas.auth import (
    AuthTokenResponse,
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    LoginRequest,
    ResetPasswordRequest,
    SignupRequest,
)
from ....schemas.common import AppMessage
from ....schemas.users import UserRead
from ....services.auth import AuthService


router = APIRouter()


@router.post("/signup", response_model=AuthTokenResponse, status_code=201)
def signup(payload: SignupRequest, auth_service: AuthService = Depends(get_auth_service)) -> AuthTokenResponse:
    return auth_service.signup(payload)


@router.post("/login", response_model=AuthTokenResponse)
def login(payload: LoginRequest, auth_service: AuthService = Depends(get_auth_service)) -> AuthTokenResponse:
    return auth_service.login(payload)


@router.post("/forgot-password", response_model=ForgotPasswordResponse)
def forgot_password(
    payload: ForgotPasswordRequest,
    auth_service: AuthService = Depends(get_auth_service),
) -> ForgotPasswordResponse:
    return auth_service.forgot_password(payload)


@router.post("/reset-password", response_model=AppMessage)
def reset_password(
    payload: ResetPasswordRequest,
    auth_service: AuthService = Depends(get_auth_service),
) -> AppMessage:
    return auth_service.reset_password(payload)


@router.get("/me", response_model=UserRead)
def current_profile(current_user: dict = Depends(get_current_user)) -> UserRead:
    return AuthService._public_user(current_user)
