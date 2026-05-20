from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile

from ....api.dependencies import get_current_user, get_prediction_service
from ....schemas.predictions import PredictionHistoryResponse, PredictionResponse
from ....services.predictions import PredictionService


router = APIRouter()


@router.get("", response_model=PredictionHistoryResponse)
def list_predictions(
    limit: int = Query(default=20, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    project_id: int | None = Query(default=None, ge=1),
    current_user: dict = Depends(get_current_user),
    prediction_service: PredictionService = Depends(get_prediction_service),
) -> PredictionHistoryResponse:
    return prediction_service.list_predictions(current_user, limit=limit, offset=offset, project_id=project_id)


@router.post("", response_model=PredictionResponse)
async def create_prediction(
    image: UploadFile = File(...),
    slope: float = Form(...),
    elevation: float = Form(...),
    rainfall: float = Form(...),
    project_id: int | None = Form(default=None),
    latitude: float | None = Form(default=None),
    longitude: float | None = Form(default=None),
    persist_location: bool = Form(default=False),
    location_name: str | None = Form(default=None),
    candidate_locations: str | None = Form(default=None),
    current_user: dict = Depends(get_current_user),
    prediction_service: PredictionService = Depends(get_prediction_service),
) -> PredictionResponse:
    image_bytes = await image.read()
    return prediction_service.predict_from_upload(
        current_user=current_user,
        image_bytes=image_bytes,
        original_filename=image.filename or "upload.jpg",
        slope=slope,
        elevation=elevation,
        rainfall=rainfall,
        project_id=project_id,
        latitude=latitude,
        longitude=longitude,
        persist_location=persist_location,
        location_name=location_name,
        candidate_locations_json=candidate_locations,
    )
