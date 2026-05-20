from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

from .common import Coordinate


class DistanceRequest(BaseModel):
    origin: Coordinate
    destination: Coordinate


class DistanceResponse(BaseModel):
    distance_km: float
    distance_meters: float
    bearing_degrees: float


class RouteWaypoint(Coordinate):
    label: str | None = Field(default=None, max_length=120)


class RouteRequest(BaseModel):
    waypoints: list[RouteWaypoint] = Field(..., min_length=2, max_length=25)
    profile: Literal["driving", "walking", "cycling"] = "driving"


class RouteResponse(BaseModel):
    source: Literal["mapbox", "fallback"]
    distance_km: float
    estimated_duration_minutes: float
    bounds: list[list[float]]
    geojson: dict[str, Any]
