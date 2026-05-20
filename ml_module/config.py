from __future__ import annotations

from dataclasses import dataclass

RISK_LABELS = ("Low", "Medium", "High")

SOIL_BASE_SUITABILITY = {
    "alluvial": 86.0,
    "arid": 50.0,
    "clay": 55.0,
    "black": 82.0,
    "sandy": 64.0,
    "loamy": 88.0,
    "rocky": 48.0,
    "gravel": 74.0,
    "laterite": 58.0,
    "mountain": 42.0,
    "red": 70.0,
    "silt": 60.0,
    "yellow": 66.0,
}


@dataclass(slots=True)
class DataConfig:
    image_size: int = 64
    val_split: float = 0.2
    seed: int = 42
    metadata_filename: str = "metadata.csv"


@dataclass(slots=True)
class CNNTrainingConfig:
    epochs: int = 18
    batch_size: int = 16
    learning_rate: float = 1e-3
    weight_decay: float = 1e-4
    label_smoothing: float = 0.05


@dataclass(slots=True)
class ForestConfig:
    n_estimators: int = 25
    max_depth: int = 6
    min_samples_split: int = 4
    min_samples_leaf: int = 2
    max_features: str = "sqrt"
    bootstrap_fraction: float = 1.0
    seed: int = 42


@dataclass(slots=True)
class RiskThresholdConfig:
    safe_slope_threshold: float = 12.0
    caution_slope_threshold: float = 20.0
    high_rainfall_threshold: float = 220.0
    extreme_rainfall_threshold: float = 300.0
    preferred_elevation_min: float = 50.0
    preferred_elevation_max: float = 350.0
    low_confidence_threshold: float = 0.60


@dataclass(slots=True)
class ArtifactConfig:
    soil_cnn_file: str = "soil_cnn.pkl"
    soil_label_file: str = "soil_labels.pkl"
    fusion_file: str = "fusion_model.pkl"
    risk_file: str = "risk_forest.pkl"
    config_file: str = "pipeline_config.pkl"
