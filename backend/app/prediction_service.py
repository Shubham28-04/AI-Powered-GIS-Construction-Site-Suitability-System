from __future__ import annotations

import json
import tempfile
from pathlib import Path
from typing import Any

from .model_loader import get_pipeline


class PredictionService:
    def __init__(self, model_dir: str | None = None) -> None:
        self.pipeline = get_pipeline(model_dir)

    def predict_from_upload(
        self,
        image_bytes: bytes,
        original_filename: str,
        slope: float,
        elevation: float,
        rainfall: float,
        candidate_locations_json: str | None = None,
    ) -> dict[str, Any]:
        suffix = Path(original_filename or "upload.jpg").suffix or ".jpg"
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as handle:
            handle.write(image_bytes)
            temp_path = Path(handle.name)

        try:
            candidate_locations = json.loads(candidate_locations_json) if candidate_locations_json else None
            return self.pipeline.predict(
                soil_image_path=temp_path,
                slope=slope,
                elevation=elevation,
                rainfall=rainfall,
                candidate_locations=candidate_locations,
            )
        finally:
            temp_path.unlink(missing_ok=True)
