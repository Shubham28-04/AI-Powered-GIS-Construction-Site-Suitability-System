from __future__ import annotations

import math
from urllib.parse import quote

from ..core.config import Settings
from ..schemas.common import Coordinate
from ..schemas.gis import DistanceResponse, RouteRequest, RouteResponse


class GisService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def calculate_distance(self, origin: Coordinate, destination: Coordinate) -> DistanceResponse:
        distance_km = _haversine_km(
            origin.latitude,
            origin.longitude,
            destination.latitude,
            destination.longitude,
        )
        return DistanceResponse(
            distance_km=round(distance_km, 3),
            distance_meters=round(distance_km * 1000.0, 1),
            bearing_degrees=round(
                _initial_bearing(
                    origin.latitude,
                    origin.longitude,
                    destination.latitude,
                    destination.longitude,
                ),
                2,
            ),
        )

    async def build_route(self, payload: RouteRequest) -> RouteResponse:
        if self.settings.mapbox_access_token:
            try:
                import httpx
            except ImportError:
                return self._build_fallback_route(payload)

            try:
                return await self._build_mapbox_route(payload)
            except httpx.HTTPError:
                pass

        return self._build_fallback_route(payload)

    async def _build_mapbox_route(self, payload: RouteRequest) -> RouteResponse:
        import httpx

        coordinates_text = ";".join(
            f"{waypoint.longitude},{waypoint.latitude}" for waypoint in payload.waypoints
        )
        endpoint = f"https://api.mapbox.com/directions/v5/mapbox/{quote(payload.profile)}/{coordinates_text}"
        params = {
            "access_token": self.settings.mapbox_access_token,
            "geometries": "geojson",
            "overview": "full",
            "alternatives": "false",
            "steps": "false",
        }

        async with httpx.AsyncClient(timeout=self.settings.geocoder_timeout_seconds) as client:
            response = await client.get(endpoint, params=params)
            response.raise_for_status()

        route = response.json()["routes"][0]
        geometry = route["geometry"]
        return RouteResponse(
            source="mapbox",
            distance_km=round(float(route["distance"]) / 1000.0, 3),
            estimated_duration_minutes=round(float(route["duration"]) / 60.0, 1),
            bounds=_bounds_from_coordinates(geometry["coordinates"]),
            geojson={
                "type": "Feature",
                "geometry": geometry,
                "properties": {
                    "profile": payload.profile,
                    "source": "mapbox",
                },
            },
        )

    def _build_fallback_route(self, payload: RouteRequest) -> RouteResponse:
        coordinates = [[waypoint.longitude, waypoint.latitude] for waypoint in payload.waypoints]
        total_distance_km = 0.0
        for left, right in zip(payload.waypoints, payload.waypoints[1:]):
            total_distance_km += _haversine_km(
                left.latitude,
                left.longitude,
                right.latitude,
                right.longitude,
            )

        speed_kmh = {
            "walking": 4.8,
            "cycling": 16.0,
            "driving": 42.0,
        }[payload.profile]
        estimated_duration_minutes = 0.0 if total_distance_km == 0.0 else (total_distance_km / speed_kmh) * 60.0

        return RouteResponse(
            source="fallback",
            distance_km=round(total_distance_km, 3),
            estimated_duration_minutes=round(estimated_duration_minutes, 1),
            bounds=_bounds_from_coordinates(coordinates),
            geojson={
                "type": "Feature",
                "geometry": {
                    "type": "LineString",
                    "coordinates": coordinates,
                },
                "properties": {
                    "profile": payload.profile,
                    "source": "fallback",
                    "note": "Straight-line fallback route generated locally for visualization.",
                },
            },
        )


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


def _initial_bearing(latitude_a: float, longitude_a: float, latitude_b: float, longitude_b: float) -> float:
    latitude_a_rad = math.radians(latitude_a)
    latitude_b_rad = math.radians(latitude_b)
    delta_longitude = math.radians(longitude_b - longitude_a)

    x_component = math.sin(delta_longitude) * math.cos(latitude_b_rad)
    y_component = (
        math.cos(latitude_a_rad) * math.sin(latitude_b_rad)
        - math.sin(latitude_a_rad) * math.cos(latitude_b_rad) * math.cos(delta_longitude)
    )
    bearing = math.degrees(math.atan2(x_component, y_component))
    return (bearing + 360.0) % 360.0


def _bounds_from_coordinates(coordinates: list[list[float]]) -> list[list[float]]:
    longitudes = [coordinate[0] for coordinate in coordinates]
    latitudes = [coordinate[1] for coordinate in coordinates]
    return [
        [min(longitudes), min(latitudes)],
        [max(longitudes), max(latitudes)],
    ]
