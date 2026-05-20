from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

from .common import Coordinate


LayerType = Literal["geojson", "heatmap", "analysis", "import"]
GeofenceRuleKind = Literal["monitor", "restrict", "safe-zone"]


class LayerCreate(BaseModel):
    project_id: int | None = None
    name: str = Field(..., min_length=2, max_length=120)
    layer_type: LayerType = "geojson"
    geojson: dict[str, Any]
    style: dict[str, Any] = Field(default_factory=dict)


class LayerRead(BaseModel):
    id: int
    user_id: int
    project_id: int | None = None
    name: str
    layer_type: LayerType
    geojson: dict[str, Any]
    style: dict[str, Any]
    feature_count: int
    created_at: str


class LayerListResponse(BaseModel):
    items: list[LayerRead]
    total: int


class GeofenceCreate(BaseModel):
    project_id: int | None = None
    name: str = Field(..., min_length=2, max_length=120)
    geometry: dict[str, Any]
    rule_kind: GeofenceRuleKind = "monitor"
    radius_meters: float | None = Field(default=None, ge=0.0)


class GeofenceRead(BaseModel):
    id: int
    user_id: int
    project_id: int | None = None
    name: str
    geometry: dict[str, Any]
    rule_kind: GeofenceRuleKind
    radius_meters: float | None = None
    created_at: str


class GeofenceListResponse(BaseModel):
    items: list[GeofenceRead]
    total: int


class GeofenceEvaluateRequest(Coordinate):
    project_id: int | None = None


class GeofenceEvaluationResult(BaseModel):
    geofence_id: int
    name: str
    rule_kind: GeofenceRuleKind
    is_inside: bool
