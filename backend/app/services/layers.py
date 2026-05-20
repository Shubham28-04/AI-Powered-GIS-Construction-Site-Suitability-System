from __future__ import annotations

import math
from typing import Any

from ..repositories.spatial import SpatialRepository
from ..schemas.layers import (
    GeofenceCreate,
    GeofenceEvaluationResult,
    GeofenceEvaluateRequest,
    GeofenceListResponse,
    GeofenceRead,
    LayerCreate,
    LayerListResponse,
    LayerRead,
)


def _feature_count(geojson: dict[str, Any]) -> int:
    if geojson.get("type") == "FeatureCollection":
        return len(geojson.get("features", []))
    return 1


def _geometry_from_feature(geometry_or_feature: dict[str, Any]) -> dict[str, Any]:
    if geometry_or_feature.get("type") == "Feature":
        return geometry_or_feature.get("geometry") or {}
    return geometry_or_feature


def _point_in_ring(latitude: float, longitude: float, ring: list[list[float]]) -> bool:
    inside = False
    j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i][0], ring[i][1]
        xj, yj = ring[j][0], ring[j][1]
        intersects = ((yi > latitude) != (yj > latitude)) and (
            longitude < (xj - xi) * (latitude - yi) / ((yj - yi) or 1e-9) + xi
        )
        if intersects:
            inside = not inside
        j = i
    return inside


def _point_in_geometry(latitude: float, longitude: float, geometry: dict[str, Any]) -> bool:
    geometry_type = geometry.get("type")
    coordinates = geometry.get("coordinates") or []
    if geometry_type == "Polygon":
        return any(_point_in_ring(latitude, longitude, ring) for ring in coordinates[:1])
    if geometry_type == "MultiPolygon":
        return any(_point_in_ring(latitude, longitude, polygon[0]) for polygon in coordinates if polygon)
    if geometry_type == "Point":
        point_longitude, point_latitude = coordinates
        return math.isclose(latitude, point_latitude, abs_tol=1e-6) and math.isclose(longitude, point_longitude, abs_tol=1e-6)
    return False


def _haversine_km(latitude_a: float, longitude_a: float, latitude_b: float, longitude_b: float) -> float:
    radius_km = 6371.0088
    latitude_a_rad = math.radians(latitude_a)
    latitude_b_rad = math.radians(latitude_b)
    delta_latitude = math.radians(latitude_b - latitude_a)
    delta_longitude = math.radians(longitude_b - longitude_a)
    haversine_term = (
        math.sin(delta_latitude / 2.0) ** 2
        + math.cos(latitude_a_rad)
        * math.cos(latitude_b_rad)
        * math.sin(delta_longitude / 2.0) ** 2
    )
    return 2.0 * radius_km * math.asin(math.sqrt(haversine_term))


class LayerService:
    def __init__(self, repository: SpatialRepository) -> None:
        self.repository = repository

    def create_layer(self, current_user: dict, payload: LayerCreate) -> LayerRead:
        record = self.repository.create_layer(
            user_id=int(current_user["id"]),
            project_id=payload.project_id,
            name=payload.name,
            layer_type=payload.layer_type,
            geojson=payload.geojson,
            style=payload.style,
            feature_count=_feature_count(payload.geojson),
        )
        return LayerRead.model_validate(record)

    def list_layers(self, current_user: dict, *, project_id: int | None = None) -> LayerListResponse:
        items = [
            LayerRead.model_validate(item)
            for item in self.repository.list_layers(
                user_id=int(current_user["id"]),
                role=str(current_user["role"]),
                project_id=project_id,
            )
        ]
        return LayerListResponse(
            items=items,
            total=self.repository.count_layers(user_id=int(current_user["id"]), role=str(current_user["role"])),
        )

    def create_geofence(self, current_user: dict, payload: GeofenceCreate) -> GeofenceRead:
        record = self.repository.create_geofence(
            user_id=int(current_user["id"]),
            project_id=payload.project_id,
            name=payload.name,
            geometry=payload.geometry,
            rule_kind=payload.rule_kind,
            radius_meters=payload.radius_meters,
        )
        return GeofenceRead.model_validate(record)

    def list_geofences(self, current_user: dict, *, project_id: int | None = None) -> GeofenceListResponse:
        items = [
            GeofenceRead.model_validate(item)
            for item in self.repository.list_geofences(
                user_id=int(current_user["id"]),
                role=str(current_user["role"]),
                project_id=project_id,
            )
        ]
        return GeofenceListResponse(
            items=items,
            total=self.repository.count_geofences(user_id=int(current_user["id"]), role=str(current_user["role"])),
        )

    def evaluate_geofences(self, current_user: dict, payload: GeofenceEvaluateRequest) -> list[GeofenceEvaluationResult]:
        geofences = self.repository.list_geofences(
            user_id=int(current_user["id"]),
            role=str(current_user["role"]),
            project_id=payload.project_id,
        )
        evaluations: list[GeofenceEvaluationResult] = []
        for geofence in geofences:
            geometry = _geometry_from_feature(geofence["geometry"])
            is_inside = _point_in_geometry(payload.latitude, payload.longitude, geometry)
            if not is_inside and geometry.get("type") == "Point" and geofence.get("radius_meters"):
                longitude, latitude = geometry.get("coordinates", [0.0, 0.0])
                distance_km = _haversine_km(payload.latitude, payload.longitude, latitude, longitude)
                is_inside = distance_km * 1000.0 <= float(geofence["radius_meters"])
            evaluations.append(
                GeofenceEvaluationResult(
                    geofence_id=int(geofence["id"]),
                    name=str(geofence["name"]),
                    rule_kind=str(geofence["rule_kind"]),
                    is_inside=is_inside,
                )
            )
        return evaluations
