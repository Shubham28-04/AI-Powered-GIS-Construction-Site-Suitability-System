from __future__ import annotations

from pydantic import BaseModel, Field

from .common import RoleName


class UserRead(BaseModel):
    id: int
    email: str
    full_name: str
    company: str | None = None
    role: RoleName
    is_active: bool
    created_at: str


class UserProfileUpdate(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    company: str | None = Field(default=None, max_length=120)


class UserListResponse(BaseModel):
    items: list[UserRead]
    total: int
