from __future__ import annotations

from urllib.parse import quote

from ..core.config import Settings
from ..core.exceptions import ExternalServiceError
from ..schemas.locations import LocationSearchResponse, LocationSearchResult


class GeocodingService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    async def search(self, query: str, limit: int = 6) -> LocationSearchResponse:
        coordinate_match = self._parse_coordinate_query(query)
        if coordinate_match is not None:
            return LocationSearchResponse(query=query, items=[coordinate_match])

        if self.settings.mapbox_access_token:
            try:
                items = await self._search_mapbox(query=query, limit=limit)
                return LocationSearchResponse(query=query, items=items)
            except ExternalServiceError:
                pass

        items = await self._search_nominatim(query=query, limit=limit)
        return LocationSearchResponse(query=query, items=items)

    async def _search_mapbox(self, *, query: str, limit: int) -> list[LocationSearchResult]:
        try:
            import httpx
        except ImportError as exc:
            raise ExternalServiceError("Install backend requirements to enable Mapbox geocoding.") from exc

        encoded_query = quote(query)
        endpoint = f"https://api.mapbox.com/geocoding/v5/mapbox.places/{encoded_query}.json"
        params = {
            "access_token": self.settings.mapbox_access_token,
            "limit": limit,
            "autocomplete": "true",
        }

        try:
            async with httpx.AsyncClient(timeout=self.settings.geocoder_timeout_seconds) as client:
                response = await client.get(endpoint, params=params)
                response.raise_for_status()
        except httpx.HTTPError as exc:
            raise ExternalServiceError("Mapbox geocoding is currently unavailable.") from exc

        payload = response.json()
        results: list[LocationSearchResult] = []
        for feature in payload.get("features", []):
            center = feature.get("center") or [0.0, 0.0]
            context = feature.get("context") or []
            country = next(
                (item.get("text") for item in context if str(item.get("id", "")).startswith("country")),
                None,
            )
            results.append(
                LocationSearchResult(
                    label=feature.get("place_name", feature.get("text", query)),
                    latitude=float(center[1]),
                    longitude=float(center[0]),
                    country=country,
                    place_type=(feature.get("place_type") or [None])[0],
                    relevance=float(feature.get("relevance", 0.0)),
                    bbox=[float(value) for value in feature["bbox"]] if feature.get("bbox") else None,
                )
            )
        return results

    async def _search_nominatim(self, *, query: str, limit: int) -> list[LocationSearchResult]:
        try:
            import httpx
        except ImportError as exc:
            raise ExternalServiceError("Install backend requirements to enable location search.") from exc

        endpoint = "https://nominatim.openstreetmap.org/search"
        params = {
            "q": query,
            "format": "jsonv2",
            "addressdetails": 1,
            "limit": limit,
        }
        headers = {"User-Agent": self.settings.geocoder_user_agent}

        try:
            async with httpx.AsyncClient(timeout=self.settings.geocoder_timeout_seconds, headers=headers) as client:
                response = await client.get(endpoint, params=params)
                response.raise_for_status()
        except httpx.HTTPError as exc:
            raise ExternalServiceError("Location search is temporarily unavailable.") from exc

        results: list[LocationSearchResult] = []
        for item in response.json():
            address = item.get("address") or {}
            results.append(
                LocationSearchResult(
                    label=item.get("display_name", query),
                    latitude=float(item["lat"]),
                    longitude=float(item["lon"]),
                    country=address.get("country"),
                    place_type=item.get("type"),
                    relevance=None,
                    bbox=[float(value) for value in item["boundingbox"]] if item.get("boundingbox") else None,
                )
            )
        return results

    def _parse_coordinate_query(self, query: str) -> LocationSearchResult | None:
        parts = [part.strip() for part in query.split(",")]
        if len(parts) != 2:
            return None

        try:
            latitude = float(parts[0])
            longitude = float(parts[1])
        except ValueError:
            return None

        if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
            return None

        return LocationSearchResult(
            label=f"Coordinate point ({latitude:.4f}, {longitude:.4f})",
            latitude=latitude,
            longitude=longitude,
            country=None,
            place_type="coordinate",
            relevance=1.0,
            bbox=None,
        )
