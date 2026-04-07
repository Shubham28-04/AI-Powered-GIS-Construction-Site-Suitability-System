from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import torch

from .agire import AGIREScorer
from .cnn import load_soil_classifier, predict_soil_probabilities
from .config import ArtifactConfig, RiskThresholdConfig
from .data import LabelEncoder, load_image_array
from .fusion import MultiResolutionFusionModel
from .forest import RandomForestRiskModel
from .placement import CandidateLocation, suggest_building_location
from .uncertainty import build_uncertainty_note, compute_confidence_score
from .utils import load_pickle


class ConstructionSuitabilityPipeline:
    def __init__(
        self,
        soil_model: torch.nn.Module,
        soil_label_encoder: LabelEncoder,
        fusion_model: MultiResolutionFusionModel,
        risk_model: RandomForestRiskModel,
        image_size: int = 64,
        thresholds: RiskThresholdConfig | None = None,
        device: str = "cpu",
    ) -> None:
        self.soil_model = soil_model
        self.soil_label_encoder = soil_label_encoder
        self.fusion_model = fusion_model
        self.risk_model = risk_model
        self.image_size = image_size
        self.thresholds = thresholds or RiskThresholdConfig()
        self.agire = AGIREScorer(self.thresholds)
        self.device = device

    @classmethod
    def from_artifacts(
        cls,
        model_dir: str | Path,
        device: str = "cpu",
        artifact_config: ArtifactConfig | None = None,
    ) -> "ConstructionSuitabilityPipeline":
        artifact_config = artifact_config or ArtifactConfig()
        model_root = Path(model_dir)

        soil_model, soil_bundle = load_soil_classifier(model_root / artifact_config.soil_cnn_file, device=device)
        soil_label_encoder = load_pickle(model_root / artifact_config.soil_label_file)
        fusion_model = load_pickle(model_root / artifact_config.fusion_file)
        risk_model = load_pickle(model_root / artifact_config.risk_file)
        pipeline_config: dict[str, Any] = load_pickle(model_root / artifact_config.config_file)

        thresholds = pipeline_config.get("thresholds", RiskThresholdConfig())
        image_size = int(soil_bundle.get("image_size", pipeline_config.get("image_size", 64)))

        return cls(
            soil_model=soil_model,
            soil_label_encoder=soil_label_encoder,
            fusion_model=fusion_model,
            risk_model=risk_model,
            image_size=image_size,
            thresholds=thresholds,
            device=device,
        )

    def predict(
        self,
        soil_image_path: str | Path,
        slope: float,
        elevation: float,
        rainfall: float,
        candidate_locations: list[CandidateLocation] | None = None,
    ) -> dict[str, Any]:
        image_array = load_image_array(soil_image_path, image_size=self.image_size)
        image_tensor = torch.from_numpy(np.transpose(image_array, (2, 0, 1))).float()

        soil_probabilities = predict_soil_probabilities(
            self.soil_model,
            image_tensor=image_tensor,
            device=self.device,
        )
        soil_index = int(np.argmax(soil_probabilities))
        soil_type = self.soil_label_encoder.inverse_transform([soil_index])[0]

        fused_vector = self.fusion_model.transform(
            soil_type=soil_type,
            slope=slope,
            elevation=elevation,
            rainfall=rainfall,
            label_encoder=self.soil_label_encoder,
        )
        risk_probabilities = self.risk_model.predict_proba(fused_vector.reshape(1, -1))[0]
        risk_index = int(np.argmax(risk_probabilities))
        risk_level = self.risk_model.class_names[risk_index]

        agire_breakdown = self.agire.score(
            soil_type=soil_type,
            slope=slope,
            elevation=elevation,
            rainfall=rainfall,
            risk_probabilities=risk_probabilities,
        )
        confidence_score = compute_confidence_score(soil_probabilities, risk_probabilities)
        placement = suggest_building_location(
            slope=slope,
            elevation=elevation,
            rainfall=rainfall,
            thresholds=self.thresholds,
            candidate_locations=candidate_locations,
        )

        return {
            "soil_type": soil_type,
            "suitability_score": agire_breakdown.final_score,
            "risk_level": risk_level,
            "suggested_safe_building_location": placement["location"],
            "confidence_score": round(confidence_score * 100.0, 2),
            "uncertainty_note": build_uncertainty_note(confidence_score),
            "soil_probabilities": {
                label: round(float(probability), 4)
                for label, probability in zip(self.soil_label_encoder.classes_, soil_probabilities)
            },
            "risk_probabilities": {
                label: round(float(probability), 4)
                for label, probability in zip(self.risk_model.class_names, risk_probabilities)
            },
            "placement_reason": placement["reason"],
            "agire_breakdown": {
                "soil_component": agire_breakdown.soil_component,
                "slope_component": agire_breakdown.slope_component,
                "elevation_component": agire_breakdown.elevation_component,
                "rainfall_component": agire_breakdown.rainfall_component,
                "risk_penalty": agire_breakdown.risk_penalty,
            },
        }
