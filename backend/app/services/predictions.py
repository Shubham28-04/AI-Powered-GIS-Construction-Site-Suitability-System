from __future__ import annotations

import json
import tempfile
from json import JSONDecodeError
from pathlib import Path
from typing import Any

from pydantic import TypeAdapter

from ..core.exceptions import ResourceNotFoundError
from ..repositories.locations import LocationRepository
from ..repositories.projects import ProjectRepository
from ..repositories.spatial import SpatialRepository
from ..schemas.predictions import CandidateLocationInput, PredictionHistoryResponse, PredictionResponse
from .ml_loader import get_pipeline


class PredictionService:
    def __init__(
        self,
        *,
        location_repository: LocationRepository,
        project_repository: ProjectRepository,
        spatial_repository: SpatialRepository,
        model_dir: str | None = None,
    ) -> None:
        self.pipeline = get_pipeline(model_dir)
        self.location_repository = location_repository
        self.project_repository = project_repository
        self.spatial_repository = spatial_repository
        self._candidate_adapter = TypeAdapter(list[CandidateLocationInput])

    def predict_from_upload(
        self,
        *,
        current_user: dict[str, Any],
        image_bytes: bytes,
        original_filename: str,
        slope: float,
        elevation: float,
        rainfall: float,
        project_id: int | None = None,
        latitude: float | None = None,
        longitude: float | None = None,
        persist_location: bool = False,
        location_name: str | None = None,
        candidate_locations_json: str | None = None,
    ) -> PredictionResponse:
        suffix = Path(original_filename or "upload.jpg").suffix or ".jpg"
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as handle:
            handle.write(image_bytes)
            temp_path = Path(handle.name)

        try:
            candidate_locations = self._parse_candidates(candidate_locations_json)
            if project_id is not None:
                project = self.project_repository.get_project(
                    project_id,
                    user_id=int(current_user["id"]),
                    role=str(current_user["role"]),
                )
                if project is None:
                    raise ResourceNotFoundError(f"Project {project_id} was not found.")
            result = self.pipeline.predict(
                soil_image_path=temp_path,
                slope=slope,
                elevation=elevation,
                rainfall=rainfall,
                candidate_locations=candidate_locations,
            )

            stored_location_id: int | None = None
            if persist_location and latitude is not None and longitude is not None:
                saved = self.location_repository.create(
                    user_id=int(current_user["id"]),
                    project_id=project_id,
                    name=location_name or "Site analysis snapshot",
                    latitude=latitude,
                    longitude=longitude,
                    accuracy_meters=None,
                    source="analysis",
                    notes=f"Soil={result['soil_type']}, risk={result['risk_level']}",
                    metadata={
                        "slope": slope,
                        "elevation": elevation,
                        "rainfall": rainfall,
                        "soil_type": result["soil_type"],
                        "risk_level": result["risk_level"],
                        "suitability_score": result["suitability_score"],
                    },
                )
                stored_location_id = int(saved["id"])

            saved_prediction = self.spatial_repository.create_prediction(
                user_id=int(current_user["id"]),
                project_id=project_id,
                image_name=original_filename or "upload.jpg",
                soil_type=result["soil_type"],
                risk_level=result["risk_level"],
                suitability_score=float(result["suitability_score"]),
                confidence_score=float(result["confidence_score"]),
                payload=result,
            )

            if project_id is not None:
                self.project_repository.update_project(
                    project_id,
                    updates={
                        "risk_level": result["risk_level"],
                        "latest_suitability": float(result["suitability_score"]),
                    },
                )

            result["project_id"] = project_id
            result["stored_location_id"] = stored_location_id
            result["saved_prediction_id"] = int(saved_prediction["id"])
            result["request_metadata"] = {
                "input_coordinates": {
                    "latitude": latitude,
                    "longitude": longitude,
                }
                if latitude is not None and longitude is not None
                else None,
                "candidate_count": len(candidate_locations),
            }
            return PredictionResponse.model_validate(result)
        finally:
            temp_path.unlink(missing_ok=True)

    def list_predictions(
        self,
        current_user: dict[str, Any],
        *,
        limit: int = 20,
        offset: int = 0,
        project_id: int | None = None,
    ) -> PredictionHistoryResponse:
        items = self.spatial_repository.list_predictions(
            user_id=int(current_user["id"]),
            role=str(current_user["role"]),
            limit=limit,
            offset=offset,
            project_id=project_id,
        )
        return PredictionHistoryResponse(
            items=items,
            total=self.spatial_repository.count_predictions(
                user_id=int(current_user["id"]),
                role=str(current_user["role"]),
                project_id=project_id,
            ),
        )

    def _parse_candidates(self, candidate_locations_json: str | None) -> list[dict[str, Any]]:
        if not candidate_locations_json:
            return []

        try:
            raw_payload = json.loads(candidate_locations_json)
        except JSONDecodeError as exc:
            raise ValueError("candidate_locations must be valid JSON.") from exc

        if not isinstance(raw_payload, list):
            raise ValueError("candidate_locations must be a JSON array of candidate objects.")

        validated = self._candidate_adapter.validate_python(raw_payload)
        return [candidate.model_dump() for candidate in validated]
