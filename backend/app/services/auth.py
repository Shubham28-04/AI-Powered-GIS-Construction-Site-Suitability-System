from __future__ import annotations

from datetime import datetime, timedelta, timezone

from ..core.config import Settings
from ..core.exceptions import AuthenticationError, ConflictError, ResourceNotFoundError, ValidationError
from ..core.security import create_access_token, create_reset_token, hash_password, hash_reset_token, verify_password
from ..repositories.users import UserRepository
from ..schemas.auth import (
    AuthTokenResponse,
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    LoginRequest,
    ResetPasswordRequest,
    SignupRequest,
)
from ..schemas.common import AppMessage
from ..schemas.users import UserListResponse, UserProfileUpdate, UserRead


class AuthService:
    def __init__(self, repository: UserRepository, settings: Settings) -> None:
        self.repository = repository
        self.settings = settings

    def ensure_seed_admin(self) -> None:
        if not self.settings.seed_admin_email or not self.settings.seed_admin_password:
            return
        if self.repository.get_by_email(self.settings.seed_admin_email):
            return
        self.repository.create_user(
            email=self.settings.seed_admin_email,
            password_hash=hash_password(self.settings.seed_admin_password),
            full_name="GeoBuild Platform Admin",
            company="GeoBuild AI",
            role="admin",
        )

    def signup(self, payload: SignupRequest) -> AuthTokenResponse:
        if self.repository.get_by_email(payload.email):
            raise ConflictError("An account with this email already exists.")
        user = self.repository.create_user(
            email=payload.email,
            password_hash=hash_password(payload.password),
            full_name=payload.full_name,
            company=payload.company,
            role="user",
        )
        return self._build_auth_response(user)

    def login(self, payload: LoginRequest) -> AuthTokenResponse:
        user = self.repository.get_by_email(payload.email)
        if user is None or not verify_password(payload.password, user["password_hash"]):
            raise AuthenticationError("Invalid email or password.")
        if not user["is_active"]:
            raise AuthenticationError("Your account is inactive.")
        return self._build_auth_response(user)

    def forgot_password(self, payload: ForgotPasswordRequest) -> ForgotPasswordResponse:
        user = self.repository.get_by_email(payload.email)
        if user is None:
            return ForgotPasswordResponse(message="If the account exists, a reset flow has been prepared.")

        raw_token, token_hash = create_reset_token()
        expires_at = (datetime.now(timezone.utc) + timedelta(minutes=self.settings.password_reset_expire_minutes)).isoformat()
        self.repository.store_reset_token(user_id=int(user["id"]), token_hash=token_hash, expires_at=expires_at)
        return ForgotPasswordResponse(
            message="Reset instructions generated. In production, send this token through email.",
            reset_token=raw_token if self.settings.enable_dev_reset_tokens else None,
        )

    def reset_password(self, payload: ResetPasswordRequest) -> AppMessage:
        token_hash = hash_reset_token(payload.token)
        token_record = self.repository.get_reset_token(token_hash=token_hash)
        if token_record is None:
            raise ValidationError("The password reset token is invalid.")
        if token_record["used_at"]:
            raise ValidationError("This password reset token has already been used.")
        if datetime.fromisoformat(token_record["expires_at"]) < datetime.now(timezone.utc):
            raise ValidationError("This password reset token has expired.")

        self.repository.update_password(
            user_id=int(token_record["user_id"]),
            password_hash=hash_password(payload.new_password),
        )
        self.repository.mark_reset_token_used(int(token_record["id"]))
        return AppMessage(message="Password updated successfully.")

    def get_user(self, user_id: int) -> UserRead:
        user = self.repository.get_by_id(user_id)
        if user is None:
            raise ResourceNotFoundError("User profile was not found.")
        return self._public_user(user)

    def get_user_record(self, user_id: int) -> dict:
        user = self.repository.get_by_id(user_id)
        if user is None:
            raise AuthenticationError("User session is no longer valid.")
        return user

    def update_profile(self, current_user: dict, payload: UserProfileUpdate) -> UserRead:
        user = self.repository.update_profile(
            user_id=int(current_user["id"]),
            full_name=payload.full_name,
            company=payload.company,
        )
        return self._public_user(user)

    def list_users(self, *, limit: int = 100, offset: int = 0) -> UserListResponse:
        items = [self._public_user(user) for user in self.repository.list_users(limit=limit, offset=offset)]
        return UserListResponse(items=items, total=self.repository.count_users())

    def _build_auth_response(self, user: dict) -> AuthTokenResponse:
        token = create_access_token(
            user_id=int(user["id"]),
            email=str(user["email"]),
            role=str(user["role"]),
            settings=self.settings,
        )
        return AuthTokenResponse(access_token=token, user=self._public_user(user))

    @staticmethod
    def _public_user(user: dict) -> UserRead:
        return UserRead.model_validate(
            {
                "id": user["id"],
                "email": user["email"],
                "full_name": user["full_name"],
                "company": user.get("company"),
                "role": user["role"],
                "is_active": user["is_active"],
                "created_at": user["created_at"],
            }
        )
