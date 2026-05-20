from __future__ import annotations

from fastapi import APIRouter, Depends

from ....api.dependencies import get_current_user, get_gis_service
from ....schemas.gis import DistanceRequest, DistanceResponse, RouteRequest, RouteResponse
from ....services.gis import GisService


router = APIRouter()


@router.post("/distance", response_model=DistanceResponse)
def calculate_distance(
    payload: DistanceRequest,
    _current_user: dict = Depends(get_current_user),
    gis_service: GisService = Depends(get_gis_service),
) -> DistanceResponse:
    return gis_service.calculate_distance(payload.origin, payload.destination)


@router.post("/route", response_model=RouteResponse)
async def build_route(
    payload: RouteRequest,
    _current_user: dict = Depends(get_current_user),
    gis_service: GisService = Depends(get_gis_service),
) -> RouteResponse:
    return await gis_service.build_route(payload)
