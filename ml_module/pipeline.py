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
from .placement import (
    CandidateAssessment,
    CandidateLocation,
    build_default_location_guidance,
    coerce_candidate_locations,
    recommend_candidate_location,
)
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
        candidate_locations: list[CandidateLocation | dict[str, Any]] | None = None,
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

        current_site = self._evaluate_site(
            soil_type=soil_type,
            slope=slope,
            elevation=elevation,
            rainfall=rainfall,
            soil_probabilities=soil_probabilities,
        )
        normalized_candidates = coerce_candidate_locations(candidate_locations)
        if normalized_candidates:
            candidate_assessments: list[CandidateAssessment] = []
            for candidate in normalized_candidates:
                candidate_site = self._evaluate_site(
                    soil_type=soil_type,
                    slope=candidate.slope,
                    elevation=candidate.elevation,
                    rainfall=candidate.rainfall,
                    soil_probabilities=soil_probabilities,
                )
                candidate_assessments.append(
                    CandidateAssessment(
                        candidate=candidate,
                        suitability_score=candidate_site["agire_breakdown"].final_score,
                        risk_level=candidate_site["risk_level"],
                        confidence_score=candidate_site["confidence_score"],
                        risk_probabilities={
                            label: float(probability)
                            for label, probability in zip(
                                self.risk_model.class_names,
                                candidate_site["risk_probabilities"],
                            )
                        },
                    )
                )
            placement = recommend_candidate_location(candidate_assessments, thresholds=self.thresholds)
        else:
            placement = build_default_location_guidance(
                slope=slope,
                elevation=elevation,
                rainfall=rainfall,
                risk_level=current_site["risk_level"],
                suitability_score=current_site["agire_breakdown"].final_score,
                confidence_score=current_site["confidence_score"],
                thresholds=self.thresholds,
            )

        return {
            "soil_type": soil_type,
            "suitability_score": current_site["agire_breakdown"].final_score,
            "risk_level": current_site["risk_level"],
            "suggested_safe_building_location": placement["location"],
            "confidence_score": round(current_site["confidence_score"] * 100.0, 2),
            "uncertainty_note": build_uncertainty_note(current_site["confidence_score"]),
            "soil_probabilities": {
                label: round(float(probability), 4)
                for label, probability in zip(self.soil_label_encoder.classes_, soil_probabilities)
            },
            "risk_probabilities": {
                label: round(float(probability), 4)
                for label, probability in zip(self.risk_model.class_names, current_site["risk_probabilities"])
            },
            "placement_reason": placement["reason"],
            "placement_method": placement["method"],
            "candidate_rankings": placement["candidate_rankings"],
            "agire_breakdown": {
                "soil_component": current_site["agire_breakdown"].soil_component,
                "slope_component": current_site["agire_breakdown"].slope_component,
                "elevation_component": current_site["agire_breakdown"].elevation_component,
                "rainfall_component": current_site["agire_breakdown"].rainfall_component,
                "risk_penalty": current_site["agire_breakdown"].risk_penalty,
            },
        }

    def _evaluate_site(
        self,
        soil_type: str,
        slope: float,
        elevation: float,
        rainfall: float,
        soil_probabilities: np.ndarray,
    ) -> dict[str, Any]:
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
        return {
            "risk_probabilities": risk_probabilities,
            "risk_level": risk_level,
            "agire_breakdown": agire_breakdown,
            "confidence_score": confidence_score,
        }
