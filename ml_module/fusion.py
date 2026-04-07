from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .config import SOIL_BASE_SUITABILITY
from .data import LabelEncoder, SoilRecord


@dataclass
class SimpleStandardScaler:
    mean_: np.ndarray | None = None
    scale_: np.ndarray | None = None

    def fit(self, data: np.ndarray) -> "SimpleStandardScaler":
        matrix = np.asarray(data, dtype=np.float32)
        self.mean_ = matrix.mean(axis=0)
        self.scale_ = matrix.std(axis=0)
        self.scale_[self.scale_ == 0.0] = 1.0
        return self

    def transform(self, data: np.ndarray) -> np.ndarray:
        if self.mean_ is None or self.scale_ is None:
            raise RuntimeError("Scaler must be fitted before transform is called.")
        matrix = np.asarray(data, dtype=np.float32)
        return (matrix - self.mean_) / self.scale_


class MultiResolutionFusionModel:
    """
    Fuses soil class, slope, elevation, and rainfall into a single feature vector.

    The derived terms emulate a lightweight multi-resolution representation by mixing:
    - encoded categorical soil texture,
    - raw DEM-style variables,
    - climate features,
    - interaction terms that capture cross-effects.
    """

    def __init__(self) -> None:
        self.scaler = SimpleStandardScaler()
        self.feature_names: list[str] = []

    def fit(self, records: list[SoilRecord], label_encoder: LabelEncoder) -> "MultiResolutionFusionModel":
        raw_vectors = np.vstack(
            [
                self._build_raw_vector(
                    soil_type=record.soil_type,
                    slope=record.slope,
                    elevation=record.elevation,
                    rainfall=record.rainfall,
                    label_encoder=label_encoder,
                )
                for record in records
            ]
        )
        self.scaler.fit(raw_vectors)
        self.feature_names = self._build_feature_names(label_encoder)
        return self

    def transform(
        self,
        soil_type: str,
        slope: float,
        elevation: float,
        rainfall: float,
        label_encoder: LabelEncoder,
    ) -> np.ndarray:
        raw_vector = self._build_raw_vector(
            soil_type=soil_type,
            slope=slope,
            elevation=elevation,
            rainfall=rainfall,
            label_encoder=label_encoder,
        )
        return self.scaler.transform(raw_vector.reshape(1, -1))[0]

    def transform_records(self, records: list[SoilRecord], label_encoder: LabelEncoder) -> np.ndarray:
        matrix = np.vstack(
            [
                self._build_raw_vector(
                    soil_type=record.soil_type,
                    slope=record.slope,
                    elevation=record.elevation,
                    rainfall=record.rainfall,
                    label_encoder=label_encoder,
                )
                for record in records
            ]
        )
        return self.scaler.transform(matrix)

    def _build_raw_vector(
        self,
        soil_type: str,
        slope: float,
        elevation: float,
        rainfall: float,
        label_encoder: LabelEncoder,
    ) -> np.ndarray:
        slope = float(slope)
        elevation = float(elevation)
        rainfall = float(rainfall)
        soil_key = soil_type.lower().strip()
        soil_score = SOIL_BASE_SUITABILITY.get(soil_key, 60.0) / 100.0
        one_hot = label_encoder.one_hot(soil_type)

        engineered = np.array(
            [
                slope,
                elevation,
                rainfall,
                slope * rainfall,
                slope**2,
                np.log1p(max(elevation, 0.0)),
                np.log1p(max(rainfall, 0.0)),
                elevation / (rainfall + 1.0),
                rainfall / (elevation + 10.0),
                slope / (elevation + 10.0),
                soil_score,
                soil_score * slope,
                soil_score * rainfall,
            ],
            dtype=np.float32,
        )

        return np.concatenate([one_hot.astype(np.float32), engineered]).astype(np.float32)

    def _build_feature_names(self, label_encoder: LabelEncoder) -> list[str]:
        soil_features = [f"soil_{label}" for label in label_encoder.classes_]
        engineered = [
            "slope",
            "elevation",
            "rainfall",
            "slope_rainfall_interaction",
            "slope_squared",
            "log_elevation",
            "log_rainfall",
            "drainage_index",
            "rainfall_exposure",
            "terrain_gradient_ratio",
            "soil_base_score",
            "soil_slope_interaction",
            "soil_rainfall_interaction",
        ]
        return soil_features + engineered
