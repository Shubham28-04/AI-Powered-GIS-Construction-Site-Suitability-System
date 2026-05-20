from __future__ import annotations

from typing import Any

from ..core.exceptions import ResourceNotFoundError
from ..repositories.locations import LocationRepository
from ..schemas.locations import SavedLocationCreate, SavedLocationListResponse, SavedLocationRead


class LocationService:
    def __init__(self, repository: LocationRepository) -> None:
        self.repository = repository

    def create_location(self, current_user: dict[str, Any], payload: SavedLocationCreate) -> SavedLocationRead:
        record = self.repository.create(user_id=int(current_user["id"]), **payload.model_dump())
        return SavedLocationRead.model_validate(record)

    def list_locations(
        self,
        current_user: dict[str, Any],
        *,
        limit: int = 100,
        offset: int = 0,
        project_id: int | None = None,
    ) -> SavedLocationListResponse:
        items = [
            SavedLocationRead.model_validate(item)
            for item in self.repository.list(
                user_id=int(current_user["id"]),
                role=str(current_user["role"]),
                limit=limit,
                offset=offset,
                project_id=project_id,
            )
        ]
        return SavedLocationListResponse(
            items=items,
            total=self.repository.count(
                user_id=int(current_user["id"]),
                role=str(current_user["role"]),
                project_id=project_id,
            ),
        )

    def get_location(self, current_user: dict[str, Any], location_id: int) -> SavedLocationRead:
        record = self.repository.get(
            location_id,
            user_id=int(current_user["id"]),
            role=str(current_user["role"]),
        )
        if record is None:
            raise ResourceNotFoundError(f"Location {location_id} was not found.")
        return SavedLocationRead.model_validate(record)

    def build_geojson(
        self,
        current_user: dict[str, Any],
        *,
        limit: int = 500,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        items = self.repository.list(
            user_id=int(current_user["id"]),
            role=str(current_user["role"]),
            limit=limit,
            offset=0,
            project_id=project_id,
        )
        return {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "geometry": {
                        "type": "Point",
                        "coordinates": [item["longitude"], item["latitude"]],
                    },
                    "properties": {
                        "id": item["id"],
                        "user_id": item["user_id"],
                        "project_id": item["project_id"],
                        "name": item["name"],
                        "source": item["source"],
                        "accuracy_meters": item["accuracy_meters"],
                        "created_at": item["created_at"],
                        "notes": item["notes"],
                        "metadata": item["metadata"],
                    },
                }
                for item in items
            ],
        }
