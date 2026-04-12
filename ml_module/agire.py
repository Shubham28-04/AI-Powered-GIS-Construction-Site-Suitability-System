from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .config import RiskThresholdConfig, SOIL_BASE_SUITABILITY
from .utils import clamp


def derive_risk_label(
    soil_type: str,
    slope: float,
    elevation: float,
    rainfall: float,
    thresholds: RiskThresholdConfig | None = None,
) -> str:
    thresholds = thresholds or RiskThresholdConfig()
    score = 0.0
    soil_key = soil_type.lower().strip()
    soil_penalty = {
        "alluvial": 0.2,
        "arid": 1.2,
        "black": 0.4,
        "loamy": 0.0,
        "gravel": 0.3,
        "sandy": 0.7,
        "clay": 1.2,
        "laterite": 0.8,
        "mountain": 1.5,
        "red": 0.6,
        "silt": 0.9,
        "rocky": 1.1,
        "yellow": 0.7,
    }.get(soil_key, 0.8)

    if slope > thresholds.caution_slope_threshold:
        score += 2.0
    elif slope > thresholds.safe_slope_threshold:
        score += 1.0

    if rainfall > thresholds.extreme_rainfall_threshold:
        score += 2.0
    elif rainfall > thresholds.high_rainfall_threshold:
        score += 1.0

    if elevation < thresholds.preferred_elevation_min or elevation > thresholds.preferred_elevation_max:
        score += 0.8

    score += soil_penalty

    if score >= 3.2:
        return "High"
    if score >= 1.8:
        return "Medium"
    return "Low"


@dataclass
class AGIREBreakdown:
    soil_component: float
    slope_component: float
    elevation_component: float
    rainfall_component: float
    risk_penalty: float
    final_score: float


class AGIREScorer:
    """Adaptive Geo-Intelligent Risk Engine scoring logic."""

    def __init__(self, thresholds: RiskThresholdConfig | None = None) -> None:
        self.thresholds = thresholds or RiskThresholdConfig()

    def score(
        self,
        soil_type: str,
        slope: float,
        elevation: float,
        rainfall: float,
        risk_probabilities: np.ndarray,
    ) -> AGIREBreakdown:
        soil_component = self._soil_component(soil_type)
        slope_component = self._slope_component(float(slope))
        elevation_component = self._elevation_component(float(elevation))
        rainfall_component = self._rainfall_component(float(rainfall))

        base_score = (
            0.30 * soil_component
            + 0.30 * slope_component
            + 0.15 * elevation_component
            + 0.25 * rainfall_component
        )

        probabilities = np.asarray(risk_probabilities, dtype=np.float32)
        medium_probability = float(probabilities[1]) if probabilities.size > 1 else 0.0
        high_probability = float(probabilities[2]) if probabilities.size > 2 else 0.0
        risk_penalty = 18.0 * medium_probability + 36.0 * high_probability
        final_score = clamp(base_score - risk_penalty, 0.0, 100.0)

        return AGIREBreakdown(
            soil_component=round(soil_component, 2),
            slope_component=round(slope_component, 2),
            elevation_component=round(elevation_component, 2),
            rainfall_component=round(rainfall_component, 2),
            risk_penalty=round(risk_penalty, 2),
            final_score=round(final_score, 2),
        )

    def _soil_component(self, soil_type: str) -> float:
        return SOIL_BASE_SUITABILITY.get(soil_type.lower().strip(), 60.0)

    def _slope_component(self, slope: float) -> float:
        thresholds = self.thresholds
        if slope <= thresholds.safe_slope_threshold:
            return clamp(100.0 - slope * 2.2, 65.0, 100.0)
        if slope <= thresholds.caution_slope_threshold:
            decay = (slope - thresholds.safe_slope_threshold) * 5.5
            return clamp(75.0 - decay, 25.0, 74.0)
        decay = (slope - thresholds.caution_slope_threshold) * 3.0
        return clamp(35.0 - decay, 0.0, 35.0)

    def _elevation_component(self, elevation: float) -> float:
        thresholds = self.thresholds
        if thresholds.preferred_elevation_min <= elevation <= thresholds.preferred_elevation_max:
            return 100.0
        if elevation < thresholds.preferred_elevation_min:
            return clamp(100.0 - (thresholds.preferred_elevation_min - elevation) * 0.8, 20.0, 100.0)
        return clamp(100.0 - (elevation - thresholds.preferred_elevation_max) * 0.18, 20.0, 100.0)

    def _rainfall_component(self, rainfall: float) -> float:
        thresholds = self.thresholds
        if rainfall <= thresholds.high_rainfall_threshold:
            return clamp(100.0 - rainfall * 0.16, 60.0, 100.0)
        if rainfall <= thresholds.extreme_rainfall_threshold:
            return clamp(70.0 - (rainfall - thresholds.high_rainfall_threshold) * 0.40, 20.0, 70.0)
        return clamp(20.0 - (rainfall - thresholds.extreme_rainfall_threshold) * 0.12, 0.0, 20.0)
