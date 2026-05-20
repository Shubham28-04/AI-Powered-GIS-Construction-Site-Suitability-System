from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from ....api.dependencies import get_current_user, get_geocoding_service, get_location_service
from ....schemas.locations import (
    LocationSearchResponse,
    SavedLocationCreate,
    SavedLocationListResponse,
    SavedLocationRead,
)
from ....services.geocoding import GeocodingService
from ....services.locations import LocationService


router = APIRouter()


@router.get("", response_model=SavedLocationListResponse)
def list_locations(
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    project_id: int | None = Query(default=None, ge=1),
    current_user: dict = Depends(get_current_user),
    location_service: LocationService = Depends(get_location_service),
) -> SavedLocationListResponse:
    return location_service.list_locations(current_user, limit=limit, offset=offset, project_id=project_id)


@router.post("", response_model=SavedLocationRead, status_code=201)
def create_location(
    payload: SavedLocationCreate,
    current_user: dict = Depends(get_current_user),
    location_service: LocationService = Depends(get_location_service),
) -> SavedLocationRead:
    return location_service.create_location(current_user, payload)


@router.get("/geojson")
def locations_geojson(
    limit: int = Query(default=500, ge=1, le=5000),
    project_id: int | None = Query(default=None, ge=1),
    current_user: dict = Depends(get_current_user),
    location_service: LocationService = Depends(get_location_service),
) -> dict:
    return location_service.build_geojson(current_user, limit=limit, project_id=project_id)


@router.get("/search", response_model=LocationSearchResponse)
async def search_locations(
    q: str = Query(..., min_length=2, max_length=120),
    limit: int = Query(default=6, ge=1, le=10),
    _current_user: dict = Depends(get_current_user),
    geocoding_service: GeocodingService = Depends(get_geocoding_service),
) -> LocationSearchResponse:
    return await geocoding_service.search(query=q, limit=limit)


@router.get("/{location_id}", response_model=SavedLocationRead)
def get_location(
    location_id: int,
    current_user: dict = Depends(get_current_user),
    location_service: LocationService = Depends(get_location_service),
) -> SavedLocationRead:
    return location_service.get_location(current_user, location_id)
