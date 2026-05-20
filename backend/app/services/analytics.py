from __future__ import annotations

import math
from typing import Any

from ..repositories.locations import LocationRepository
from ..repositories.projects import ProjectRepository
from ..repositories.spatial import SpatialRepository
from ..schemas.analytics import (
    ActivityItem,
    DashboardOverviewResponse,
    MapInsightRequest,
    MapInsightResponse,
    MetricSnapshot,
    PolygonAnalysisRequest,
    PolygonAnalysisResponse,
    RiskBreakdownItem,
)
from ..schemas.common import Coordinate


def _extract_polygon(geometry_or_feature: dict[str, Any]) -> list[list[float]]:
    geometry = geometry_or_feature.get("geometry") if geometry_or_feature.get("type") == "Feature" else geometry_or_feature
    geometry = geometry or {}
    coordinates = geometry.get("coordinates") or []
    if geometry.get("type") == "Polygon" and coordinates:
        return coordinates[0]
    if geometry.get("type") == "MultiPolygon" and coordinates and coordinates[0]:
        return coordinates[0][0]
    raise ValueError("Polygon analysis requires a Polygon or MultiPolygon geometry.")


def _point_in_polygon(latitude: float, longitude: float, polygon: list[list[float]]) -> bool:
    inside = False
    previous_index = len(polygon) - 1
    for index, coordinate in enumerate(polygon):
        xi, yi = coordinate[0], coordinate[1]
        xj, yj = polygon[previous_index][0], polygon[previous_index][1]
        intersects = ((yi > latitude) != (yj > latitude)) and (
            longitude < (xj - xi) * (latitude - yi) / ((yj - yi) or 1e-9) + xi
        )
        if intersects:
            inside = not inside
        previous_index = index
    return inside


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


def _polygon_perimeter_km(polygon: list[list[float]]) -> float:
    total = 0.0
    for left, right in zip(polygon, polygon[1:] + polygon[:1]):
        total += _haversine_km(left[1], left[0], right[1], right[0])
    return total


def _polygon_area_sq_km(polygon: list[list[float]]) -> float:
    average_latitude = sum(coordinate[1] for coordinate in polygon) / len(polygon)
    latitude_factor = 111.32
    longitude_factor = 111.32 * math.cos(math.radians(average_latitude))
    projected = [(coordinate[0] * longitude_factor, coordinate[1] * latitude_factor) for coordinate in polygon]
    area = 0.0
    for left, right in zip(projected, projected[1:] + projected[:1]):
        area += left[0] * right[1] - right[0] * left[1]
    return abs(area) / 2.0


def _polygon_centroid(polygon: list[list[float]]) -> Coordinate:
    longitude = sum(point[0] for point in polygon) / len(polygon)
    latitude = sum(point[1] for point in polygon) / len(polygon)
    return Coordinate(latitude=latitude, longitude=longitude)


class AnalyticsService:
    def __init__(
        self,
        project_repository: ProjectRepository,
        location_repository: LocationRepository,
        spatial_repository: SpatialRepository,
    ) -> None:
        self.project_repository = project_repository
        self.location_repository = location_repository
        self.spatial_repository = spatial_repository

    def dashboard_overview(self, current_user: dict) -> DashboardOverviewResponse:
        user_id = int(current_user["id"])
        role = str(current_user["role"])
        project_total = self.project_repository.count_projects(user_id=user_id, role=role)
        location_total = self.location_repository.count(user_id=user_id, role=role)
        layer_total = self.spatial_repository.count_layers(user_id=user_id, role=role)
        geofence_total = self.spatial_repository.count_geofences(user_id=user_id, role=role)
        prediction_total = self.spatial_repository.count_predictions(user_id=user_id, role=role)

        recent_projects = self.project_repository.list_projects(user_id=user_id, role=role, limit=4, offset=0)
        recent_predictions = self.spatial_repository.list_predictions(user_id=user_id, role=role, limit=8, offset=0)

        risk_totals = {"Low": 0, "Medium": 0, "High": 0}
        for prediction in recent_predictions:
            risk_totals[str(prediction["risk_level"])] = risk_totals.get(str(prediction["risk_level"]), 0) + 1

        recent_activity = [
            ActivityItem(
                title=f"Prediction for {prediction['soil_type']}",
                subtitle=f"{prediction['risk_level']} risk at {prediction['suitability_score']:.1f} suitability",
                timestamp=prediction["created_at"],
            )
            for prediction in recent_predictions[:4]
        ]
        recent_activity.extend(
            ActivityItem(
                title=project["name"],
                subtitle=f"{project['status']} project",
                timestamp=project["updated_at"],
            )
            for project in recent_projects[:4]
        )

        metrics = [
            MetricSnapshot(label="Projects", value=str(project_total), note="Tracked GIS workspaces", tone="primary"),
            MetricSnapshot(label="Locations", value=str(location_total), note="Saved site points", tone="accent"),
            MetricSnapshot(label="Layers", value=str(layer_total), note="GeoJSON and heatmap layers", tone="default"),
            MetricSnapshot(label="AI Runs", value=str(prediction_total), note="Stored AI analysis results", tone="success"),
            MetricSnapshot(label="Geofences", value=str(geofence_total), note="Monitored zones", tone="warning"),
        ]

        ai_summary = (
            f"The workspace currently tracks {project_total} project(s), {location_total} saved location(s), "
            f"and {prediction_total} AI prediction run(s). Recent activity suggests "
            f"{'elevated' if risk_totals.get('High', 0) else 'managed'} construction risk pressure."
        )

        return DashboardOverviewResponse(
            metrics=metrics,
            risk_distribution=[RiskBreakdownItem(label=label, total=total) for label, total in risk_totals.items()],
            recent_activity=sorted(recent_activity, key=lambda item: item.timestamp, reverse=True)[:6],
            ai_summary=ai_summary,
        )

    def polygon_analysis(self, current_user: dict, payload: PolygonAnalysisRequest) -> PolygonAnalysisResponse:
        polygon = _extract_polygon(payload.geometry)
        centroid = _polygon_centroid(polygon)
        locations = self.location_repository.list(
            user_id=int(current_user["id"]),
            role=str(current_user["role"]),
            limit=2000,
            offset=0,
            project_id=payload.project_id,
        )
        intersecting_locations = sum(
            1 for location in locations if _point_in_polygon(location["latitude"], location["longitude"], polygon)
        )
        area_sq_km = _polygon_area_sq_km(polygon)
        perimeter_km = _polygon_perimeter_km(polygon)
        return PolygonAnalysisResponse(
            area_sq_km=round(area_sq_km, 3),
            perimeter_km=round(perimeter_km, 3),
            centroid=centroid,
            intersecting_locations=intersecting_locations,
            summary=(
                f"The selected polygon spans about {area_sq_km:.2f} sq km with {intersecting_locations} "
                "tracked location(s) inside it."
            ),
        )

    def map_insights(self, current_user: dict, payload: MapInsightRequest) -> MapInsightResponse:
        locations = self.location_repository.list(
            user_id=int(current_user["id"]),
            role=str(current_user["role"]),
            limit=500,
            offset=0,
            project_id=payload.project_id,
        )
        predictions = self.spatial_repository.list_predictions(
            user_id=int(current_user["id"]),
            role=str(current_user["role"]),
            limit=12,
            offset=0,
            project_id=payload.project_id,
        )
        high_risk_count = sum(1 for prediction in predictions if prediction["risk_level"] == "High")
        overlay_features = 0
        if payload.overlay_geojson and payload.overlay_geojson.get("type") == "FeatureCollection":
            overlay_features = len(payload.overlay_geojson.get("features", []))

        selected_note = ""
        if payload.selected_location:
            selected_note = (
                f" Selected location is at {payload.selected_location.latitude:.4f}, "
                f"{payload.selected_location.longitude:.4f}."
            )

        risk_label = "Low"
        if high_risk_count >= 3:
            risk_label = "High"
        elif high_risk_count >= 1 or overlay_features >= 10:
            risk_label = "Medium"

        return MapInsightResponse(
            headline="AI map insight generated",
            recommendation=(
                f"Focus new construction review on zones with dense historic activity and confirm drainage in any "
                f"polygon with multiple tracked points.{selected_note}"
            ),
            risk_label=risk_label,
            highlights=[
                f"{len(locations)} saved location(s) available for clustering and filtering.",
                f"{len(predictions)} recent AI prediction(s) contribute to this insight.",
                f"{overlay_features} overlay feature(s) are active in the current GIS workspace.",
            ],
        )
