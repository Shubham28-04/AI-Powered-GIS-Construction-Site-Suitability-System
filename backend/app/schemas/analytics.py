from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from .common import Coordinate


class MetricSnapshot(BaseModel):
    label: str
    value: str
    note: str
    tone: str = "default"


class RiskBreakdownItem(BaseModel):
    label: str
    total: int


class ActivityItem(BaseModel):
    title: str
    subtitle: str
    timestamp: str


class DashboardOverviewResponse(BaseModel):
    metrics: list[MetricSnapshot]
    risk_distribution: list[RiskBreakdownItem]
    recent_activity: list[ActivityItem]
    ai_summary: str


class PolygonAnalysisRequest(BaseModel):
    geometry: dict[str, Any]
    project_id: int | None = None


class PolygonAnalysisResponse(BaseModel):
    area_sq_km: float
    perimeter_km: float
    centroid: Coordinate
    intersecting_locations: int
    summary: str


class MapInsightRequest(BaseModel):
    project_id: int | None = None
    selected_location: Coordinate | None = None
    overlay_geojson: dict[str, Any] | None = None


class MapInsightResponse(BaseModel):
    headline: str
    recommendation: str
    risk_label: str
    highlights: list[str] = Field(default_factory=list)
