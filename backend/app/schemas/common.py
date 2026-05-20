from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


RoleName = Literal["admin", "user"]


class Coordinate(BaseModel):
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)


class AppMessage(BaseModel):
    message: str


class CoordinatesEnvelope(BaseModel):
    model_config = ConfigDict(extra="ignore")

    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)


class PaginationMeta(BaseModel):
    total: int
    limit: int
    offset: int
