from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .config import RiskThresholdConfig


@dataclass
class CandidateLocation:
    label: str
    slope: float
    elevation: float
    rainfall: float
    x: float | None = None
    y: float | None = None


def load_candidate_locations(file_path: str | Path) -> list[CandidateLocation]:
    payload = json.loads(Path(file_path).read_text(encoding="utf-8"))
    candidates: list[CandidateLocation] = []
    for item in payload:
        candidates.append(
            CandidateLocation(
                label=str(item["label"]),
                slope=float(item["slope"]),
                elevation=float(item["elevation"]),
                rainfall=float(item["rainfall"]),
                x=float(item["x"]) if item.get("x") is not None else None,
                y=float(item["y"]) if item.get("y") is not None else None,
            )
        )
    return candidates


def suggest_building_location(
    slope: float,
    elevation: float,
    rainfall: float,
    thresholds: RiskThresholdConfig,
    candidate_locations: list[CandidateLocation] | None = None,
) -> dict[str, str | bool]:
    if candidate_locations:
        return _suggest_from_candidates(candidate_locations, thresholds)

    if slope > thresholds.safe_slope_threshold and rainfall > thresholds.high_rainfall_threshold:
        return {
            "location": "Move toward an elevated, flatter terrace outside concentrated runoff paths.",
            "is_current_point_safe": False,
            "reason": "The current point exceeds both slope and rainfall safety rules.",
        }
    if slope > thresholds.safe_slope_threshold:
        return {
            "location": "Shift construction to the nearest flatter bench with slope below the safe threshold.",
            "is_current_point_safe": False,
            "reason": "The current point is too steep for the default siting rule.",
        }
    if rainfall > thresholds.high_rainfall_threshold:
        return {
            "location": "Use the highest well-drained patch away from stormwater concentration zones.",
            "is_current_point_safe": False,
            "reason": "The current point falls in a high-rainfall zone.",
        }
    if elevation < thresholds.preferred_elevation_min:
        return {
            "location": "Place the structure on the highest locally flat patch within the parcel.",
            "is_current_point_safe": True,
            "reason": "Slope and rainfall are acceptable, but a slightly higher patch would improve drainage resilience.",
        }
    return {
        "location": "The surveyed point is acceptable; prefer the highest locally flat patch within the parcel.",
        "is_current_point_safe": True,
        "reason": "The current point satisfies the default slope and rainfall safety rules.",
    }


def _suggest_from_candidates(
    candidate_locations: list[CandidateLocation],
    thresholds: RiskThresholdConfig,
) -> dict[str, str | bool]:
    safe_candidates: list[tuple[float, CandidateLocation]] = []
    fallback_candidates: list[tuple[float, CandidateLocation]] = []

    for candidate in candidate_locations:
        score = _candidate_score(candidate, thresholds)
        fallback_candidates.append((score, candidate))
        if candidate.slope <= thresholds.safe_slope_threshold and candidate.rainfall <= thresholds.high_rainfall_threshold:
            safe_candidates.append((score, candidate))

    chosen_score, chosen_candidate = max(safe_candidates or fallback_candidates, key=lambda item: item[0])
    coordinate_suffix = ""
    if chosen_candidate.x is not None and chosen_candidate.y is not None:
        coordinate_suffix = f" (x={chosen_candidate.x:.2f}, y={chosen_candidate.y:.2f})"

    if safe_candidates:
        return {
            "location": f"{chosen_candidate.label}{coordinate_suffix}",
            "is_current_point_safe": True,
            "reason": f"Selected the safest candidate based on low slope, controlled rainfall, and drainage-friendly elevation. Score={chosen_score:.1f}.",
        }

    return {
        "location": f"{chosen_candidate.label}{coordinate_suffix}",
        "is_current_point_safe": False,
        "reason": "No candidate satisfied the strict slope/rainfall rules, so the best fallback drainage location was selected for manual review.",
    }


def _candidate_score(candidate: CandidateLocation, thresholds: RiskThresholdConfig) -> float:
    slope_penalty = candidate.slope * 4.0
    rainfall_penalty = max(0.0, candidate.rainfall - thresholds.high_rainfall_threshold) * 0.35
    elevation_penalty = _elevation_penalty(candidate.elevation, thresholds)
    return 100.0 - slope_penalty - rainfall_penalty - elevation_penalty


def _elevation_penalty(elevation: float, thresholds: RiskThresholdConfig) -> float:
    if thresholds.preferred_elevation_min <= elevation <= thresholds.preferred_elevation_max:
        return 0.0
    if elevation < thresholds.preferred_elevation_min:
        return (thresholds.preferred_elevation_min - elevation) * 0.4
    return (elevation - thresholds.preferred_elevation_max) * 0.12
