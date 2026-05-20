from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

from .config import RiskThresholdConfig


@dataclass(slots=True)
class CandidateLocation:
    label: str
    slope: float
    elevation: float
    rainfall: float
    x: float | None = None
    y: float | None = None


@dataclass(slots=True)
class CandidateAssessment:
    candidate: CandidateLocation
    suitability_score: float
    risk_level: str
    confidence_score: float
    risk_probabilities: dict[str, float]


def load_candidate_locations(file_path: str | Path) -> list[CandidateLocation]:
    payload = json.loads(Path(file_path).read_text(encoding="utf-8"))
    return coerce_candidate_locations(payload)


def coerce_candidate_locations(
    candidate_locations: Sequence[CandidateLocation | Mapping[str, Any]] | None,
) -> list[CandidateLocation]:
    if not candidate_locations:
        return []

    normalized: list[CandidateLocation] = []
    for index, item in enumerate(candidate_locations, start=1):
        if isinstance(item, CandidateLocation):
            normalized.append(item)
            continue
        if not isinstance(item, Mapping):
            raise ValueError(
                f"Candidate location #{index} must be an object with label, slope, elevation, and rainfall fields."
            )

        try:
            normalized.append(
                CandidateLocation(
                    label=str(item["label"]),
                    slope=float(item["slope"]),
                    elevation=float(item["elevation"]),
                    rainfall=float(item["rainfall"]),
                    x=float(item["x"]) if item.get("x") is not None else None,
                    y=float(item["y"]) if item.get("y") is not None else None,
                )
            )
        except KeyError as exc:
            raise ValueError(f"Candidate location #{index} is missing required field: {exc.args[0]}.") from exc
        except (TypeError, ValueError) as exc:
            raise ValueError(
                f"Candidate location #{index} has invalid numeric values for slope, elevation, rainfall, x, or y."
            ) from exc

    return normalized


def build_default_location_guidance(
    slope: float,
    elevation: float,
    rainfall: float,
    risk_level: str,
    suitability_score: float,
    confidence_score: float,
    thresholds: RiskThresholdConfig,
) -> dict[str, Any]:
    if slope > thresholds.safe_slope_threshold and rainfall > thresholds.high_rainfall_threshold:
        location = "Move toward an elevated, flatter terrace outside concentrated runoff paths."
        is_safe = False
        reason = "The current point exceeds both slope and rainfall safety rules."
    elif slope > thresholds.safe_slope_threshold:
        location = "Shift construction to the nearest flatter bench with slope below the safe threshold."
        is_safe = False
        reason = "The current point is too steep for the default siting rule."
    elif rainfall > thresholds.high_rainfall_threshold:
        location = "Use the highest well-drained patch away from stormwater concentration zones."
        is_safe = False
        reason = "The current point falls in a high-rainfall zone."
    elif elevation < thresholds.preferred_elevation_min:
        location = "Place the structure on the highest locally flat patch within the parcel."
        is_safe = True
        reason = "Slope and rainfall are acceptable, but a slightly higher patch would improve drainage resilience."
    else:
        location = "The surveyed point is acceptable; prefer the highest locally flat patch within the parcel."
        is_safe = True
        reason = "The current point satisfies the default slope and rainfall safety rules."

    return {
        "location": location,
        "is_current_point_safe": is_safe,
        "reason": (
            f"{reason} Current site score={suitability_score:.1f}, risk={risk_level}, "
            f"confidence={confidence_score * 100.0:.1f}%."
        ),
        "method": "site_guidance_rules",
        "candidate_rankings": [],
    }


def recommend_candidate_location(
    candidate_assessments: Sequence[CandidateAssessment],
    thresholds: RiskThresholdConfig,
) -> dict[str, Any]:
    if not candidate_assessments:
        raise ValueError("At least one candidate assessment is required for placement ranking.")

    ranked_candidates: list[tuple[float, bool, CandidateAssessment]] = []
    for assessment in candidate_assessments:
        rule_safe = _passes_primary_rules(assessment.candidate, thresholds)
        rank_score = _candidate_rank_score(assessment, thresholds, rule_safe)
        ranked_candidates.append((rank_score, rule_safe, assessment))

    ranked_candidates.sort(key=lambda item: item[0], reverse=True)
    top_score, top_rule_safe, top_assessment = ranked_candidates[0]
    top_location = format_candidate_location(top_assessment.candidate)

    if top_rule_safe:
        reason = (
            f"AI-guided placement ranking selected {top_location} because it produced the strongest combined "
            f"suitability, low predicted risk, and stable confidence while staying within slope/rainfall safety limits. "
            f"Rank score={top_score:.1f}."
        )
    else:
        reason = (
            f"AI-guided placement ranking found no fully safe candidate under the default thresholds, so it selected "
            f"{top_location} as the best fallback based on model score, predicted risk, and confidence. "
            f"Rank score={top_score:.1f}. Manual review is advised."
        )

    serialized_rankings = [
        _serialize_candidate_assessment(
            assessment=assessment,
            rank_score=rank_score,
            rule_safe=rule_safe,
            is_top_choice=index == 0,
        )
        for index, (rank_score, rule_safe, assessment) in enumerate(ranked_candidates)
    ]

    return {
        "location": top_location,
        "is_current_point_safe": top_rule_safe,
        "reason": reason,
        "method": "ai_candidate_ranking",
        "candidate_rankings": serialized_rankings,
    }


def format_candidate_location(candidate: CandidateLocation) -> str:
    coordinate_suffix = ""
    if candidate.x is not None and candidate.y is not None:
        coordinate_suffix = f" (x={candidate.x:.2f}, y={candidate.y:.2f})"
    return f"{candidate.label}{coordinate_suffix}"


def _passes_primary_rules(candidate: CandidateLocation, thresholds: RiskThresholdConfig) -> bool:
    return candidate.slope <= thresholds.safe_slope_threshold and candidate.rainfall <= thresholds.high_rainfall_threshold


def _candidate_rank_score(
    assessment: CandidateAssessment,
    thresholds: RiskThresholdConfig,
    rule_safe: bool,
) -> float:
    candidate = assessment.candidate
    medium_probability = float(assessment.risk_probabilities.get("Medium", 0.0))
    high_probability = float(assessment.risk_probabilities.get("High", 0.0))

    slope_penalty = max(0.0, candidate.slope - thresholds.safe_slope_threshold) * 1.10
    rainfall_penalty = max(0.0, candidate.rainfall - thresholds.high_rainfall_threshold) * 0.08
    elevation_penalty = _elevation_penalty(candidate.elevation, thresholds)
    uncertainty_penalty = (1.0 - assessment.confidence_score) * 10.0
    safety_bonus = 6.0 if rule_safe else -6.0

    return (
        assessment.suitability_score
        + safety_bonus
        - slope_penalty
        - rainfall_penalty
        - elevation_penalty
        - 6.0 * medium_probability
        - 14.0 * high_probability
        - uncertainty_penalty
    )


def _serialize_candidate_assessment(
    assessment: CandidateAssessment,
    rank_score: float,
    rule_safe: bool,
    is_top_choice: bool,
) -> dict[str, Any]:
    candidate = assessment.candidate
    return {
        "label": candidate.label,
        "location": format_candidate_location(candidate),
        "slope": round(candidate.slope, 2),
        "elevation": round(candidate.elevation, 2),
        "rainfall": round(candidate.rainfall, 2),
        "suitability_score": round(assessment.suitability_score, 2),
        "risk_level": assessment.risk_level,
        "confidence_score": round(assessment.confidence_score * 100.0, 2),
        "rank_score": round(rank_score, 2),
        "rule_safe": rule_safe,
        "is_top_choice": is_top_choice,
        "risk_probabilities": {
            label: round(float(probability), 4) for label, probability in assessment.risk_probabilities.items()
        },
    }


def _elevation_penalty(elevation: float, thresholds: RiskThresholdConfig) -> float:
    if thresholds.preferred_elevation_min <= elevation <= thresholds.preferred_elevation_max:
        return 0.0
    if elevation < thresholds.preferred_elevation_min:
        return (thresholds.preferred_elevation_min - elevation) * 0.25
    return (elevation - thresholds.preferred_elevation_max) * 0.08
