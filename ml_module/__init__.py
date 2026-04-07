"""Machine learning module for the GIS Construction Site Suitability System."""

from .agire import AGIREScorer, derive_risk_label
from .cnn import SoilClassifierCNN
from .data import LabelEncoder, SoilImageDataset, SoilRecord, load_records
from .fusion import MultiResolutionFusionModel
from .forest import RandomForestRiskModel
from .pipeline import ConstructionSuitabilityPipeline

__all__ = [
    "AGIREScorer",
    "ConstructionSuitabilityPipeline",
    "LabelEncoder",
    "MultiResolutionFusionModel",
    "RandomForestRiskModel",
    "SoilClassifierCNN",
    "SoilImageDataset",
    "SoilRecord",
    "derive_risk_label",
    "load_records",
]
