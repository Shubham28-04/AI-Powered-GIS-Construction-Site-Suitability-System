from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


ProjectStatus = Literal["draft", "active", "monitoring", "archived"]


class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    status: ProjectStatus = "draft"
    latitude: float | None = Field(default=None, ge=-90.0, le=90.0)
    longitude: float | None = Field(default=None, ge=-180.0, le=180.0)


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    status: ProjectStatus | None = None
    latitude: float | None = Field(default=None, ge=-90.0, le=90.0)
    longitude: float | None = Field(default=None, ge=-180.0, le=180.0)
    risk_level: str | None = Field(default=None, max_length=32)
    latest_suitability: float | None = None


class ProjectRead(BaseModel):
    id: int
    user_id: int
    name: str
    description: str | None = None
    status: ProjectStatus
    latitude: float | None = None
    longitude: float | None = None
    risk_level: str | None = None
    latest_suitability: float | None = None
    created_at: str
    updated_at: str


class ProjectListResponse(BaseModel):
    items: list[ProjectRead]
    total: int
