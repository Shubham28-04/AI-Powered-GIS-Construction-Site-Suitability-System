from __future__ import annotations

import sys
from functools import lru_cache
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml_module.pipeline import ConstructionSuitabilityPipeline


DEFAULT_MODEL_DIR = PROJECT_ROOT / "ml_module" / "artifacts"


@lru_cache(maxsize=1)
def get_pipeline(model_dir: str | None = None) -> ConstructionSuitabilityPipeline:
    artifact_dir = Path(model_dir) if model_dir else DEFAULT_MODEL_DIR
    return ConstructionSuitabilityPipeline.from_artifacts(artifact_dir, device="cpu")
