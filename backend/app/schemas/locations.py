from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from .common import Coordinate


LocationSource = Literal["geolocation", "search", "manual", "map", "analysis"]


class SavedLocationCreate(Coordinate):
    name: str = Field(..., min_length=2, max_length=120)
    project_id: int | None = None
    accuracy_meters: float | None = Field(default=None, ge=0.0, le=50000.0)
    source: LocationSource = "manual"
    notes: str | None = Field(default=None, max_length=400)
    metadata: dict[str, Any] = Field(default_factory=dict)


class SavedLocationRead(SavedLocationCreate):
    id: int
    user_id: int
    created_at: str


class SavedLocationListResponse(BaseModel):
    items: list[SavedLocationRead]
    total: int


class LocationSearchResult(BaseModel):
    model_config = ConfigDict(extra="ignore")

    label: str
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    country: str | None = None
    place_type: str | None = None
    relevance: float | None = None
    bbox: list[float] | None = None


class LocationSearchResponse(BaseModel):
    query: str
    items: list[LocationSearchResult]
