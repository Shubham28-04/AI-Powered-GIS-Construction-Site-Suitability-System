from __future__ import annotations

import argparse
import sys
from pathlib import Path

if __package__ is None or __package__ == "":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
    from ml_module.pipeline import ConstructionSuitabilityPipeline
    from ml_module.placement import load_candidate_locations
    from ml_module.utils import pretty_json
else:
    from .pipeline import ConstructionSuitabilityPipeline
    from .placement import load_candidate_locations
    from .utils import pretty_json


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Predict construction suitability from GIS and soil inputs.")
    parser.add_argument("--model-dir", default="ml_module/artifacts", help="Directory containing trained model artifacts.")
    parser.add_argument("--soil-image", required=True, help="Path to the soil image.")
    parser.add_argument("--slope", required=True, type=float, help="Slope value.")
    parser.add_argument("--elevation", required=True, type=float, help="Elevation value.")
    parser.add_argument("--rainfall", required=True, type=float, help="Rainfall value.")
    parser.add_argument("--candidate-file", default=None, help="Optional JSON file with candidate building locations.")
    parser.add_argument("--device", default="cpu", choices=["cpu", "cuda"], help="Inference device.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    pipeline = ConstructionSuitabilityPipeline.from_artifacts(args.model_dir, device=args.device)
    candidates = load_candidate_locations(args.candidate_file) if args.candidate_file else None
    result = pipeline.predict(
        soil_image_path=args.soil_image,
        slope=args.slope,
        elevation=args.elevation,
        rainfall=args.rainfall,
        candidate_locations=candidates,
    )
    print(pretty_json(result))


if __name__ == "__main__":
    main()
