from __future__ import annotations

import json

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile

from ....api.dependencies import get_current_user, get_layer_service
from ....schemas.layers import (
    GeofenceCreate,
    GeofenceEvaluateRequest,
    GeofenceEvaluationResult,
    GeofenceListResponse,
    GeofenceRead,
    LayerCreate,
    LayerListResponse,
    LayerRead,
)
from ....services.layers import LayerService


router = APIRouter()


@router.get("", response_model=LayerListResponse)
def list_layers(
    project_id: int | None = Query(default=None, ge=1),
    current_user: dict = Depends(get_current_user),
    layer_service: LayerService = Depends(get_layer_service),
) -> LayerListResponse:
    return layer_service.list_layers(current_user, project_id=project_id)


@router.post("", response_model=LayerRead, status_code=201)
def create_layer(
    payload: LayerCreate,
    current_user: dict = Depends(get_current_user),
    layer_service: LayerService = Depends(get_layer_service),
) -> LayerRead:
    return layer_service.create_layer(current_user, payload)


@router.post("/upload", response_model=LayerRead, status_code=201)
async def upload_geojson(
    file: UploadFile = File(...),
    name: str = Form(...),
    layer_type: str = Form(default="geojson"),
    project_id: int | None = Form(default=None),
    style: str | None = Form(default=None),
    current_user: dict = Depends(get_current_user),
    layer_service: LayerService = Depends(get_layer_service),
) -> LayerRead:
    contents = await file.read()
    geojson = json.loads(contents.decode("utf-8"))
    style_payload = json.loads(style) if style else {}
    return layer_service.create_layer(
        current_user,
        LayerCreate(
            project_id=project_id,
            name=name,
            layer_type=layer_type,
            geojson=geojson,
            style=style_payload,
        ),
    )


@router.get("/geofences", response_model=GeofenceListResponse)
def list_geofences(
    project_id: int | None = Query(default=None, ge=1),
    current_user: dict = Depends(get_current_user),
    layer_service: LayerService = Depends(get_layer_service),
) -> GeofenceListResponse:
    return layer_service.list_geofences(current_user, project_id=project_id)


@router.post("/geofences", response_model=GeofenceRead, status_code=201)
def create_geofence(
    payload: GeofenceCreate,
    current_user: dict = Depends(get_current_user),
    layer_service: LayerService = Depends(get_layer_service),
) -> GeofenceRead:
    return layer_service.create_geofence(current_user, payload)


@router.post("/geofences/evaluate", response_model=list[GeofenceEvaluationResult])
def evaluate_geofences(
    payload: GeofenceEvaluateRequest,
    current_user: dict = Depends(get_current_user),
    layer_service: LayerService = Depends(get_layer_service),
) -> list[GeofenceEvaluationResult]:
    return layer_service.evaluate_geofences(current_user, payload)
