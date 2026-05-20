from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class CandidateLocationInput(BaseModel):
    label: str = Field(..., min_length=1, max_length=120)
    slope: float = Field(..., ge=0.0, le=90.0)
    elevation: float
    rainfall: float = Field(..., ge=0.0)
    x: float | None = None
    y: float | None = None


class CandidateRanking(BaseModel):
    label: str
    location: str
    slope: float
    elevation: float
    rainfall: float
    suitability_score: float
    risk_level: str
    confidence_score: float
    rank_score: float
    rule_safe: bool
    is_top_choice: bool
    risk_probabilities: dict[str, float]


class AgireBreakdownResponse(BaseModel):
    soil_component: float
    slope_component: float
    elevation_component: float
    rainfall_component: float
    risk_penalty: float


class PredictionResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

    soil_type: str
    suitability_score: float
    risk_level: str
    suggested_safe_building_location: str
    confidence_score: float
    uncertainty_note: str
    soil_probabilities: dict[str, float]
    risk_probabilities: dict[str, float]
    placement_reason: str
    placement_method: str
    candidate_rankings: list[CandidateRanking]
    agire_breakdown: AgireBreakdownResponse
    project_id: int | None = None
    stored_location_id: int | None = None
    saved_prediction_id: int | None = None
    request_metadata: dict[str, Any] = Field(default_factory=dict)


class PredictionHistoryRead(BaseModel):
    id: int
    project_id: int | None = None
    image_name: str
    soil_type: str
    risk_level: str
    suitability_score: float
    confidence_score: float
    created_at: str


class PredictionHistoryResponse(BaseModel):
    items: list[PredictionHistoryRead]
    total: int
