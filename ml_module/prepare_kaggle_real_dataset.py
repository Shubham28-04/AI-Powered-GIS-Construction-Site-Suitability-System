from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

import numpy as np

if __package__ is None or __package__ == "":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
    from ml_module.agire import derive_risk_label
    from ml_module.config import RiskThresholdConfig
else:
    from .agire import derive_risk_label
    from .config import RiskThresholdConfig


CLASS_MAPPING = {
    "Alluvial_Soil": "alluvial",
    "Arid_Soil": "arid",
    "Black_Soil": "black",
    "Laterite_Soil": "laterite",
    "Mountain_Soil": "mountain",
    "Red_Soil": "red",
    "Yellow_Soil": "yellow",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create metadata.csv for the Kaggle comprehensive soil dataset.")
    parser.add_argument(
        "--dataset-root",
        default="ml_module/real_dataset",
        help="Root folder that contains the downloaded Orignal-Dataset directory.",
    )
    parser.add_argument(
        "--source-dir",
        default="Orignal-Dataset",
        help="Folder name inside dataset-root that contains the raw class directories.",
    )
    parser.add_argument(
        "--metadata-file",
        default="metadata.csv",
        help="Output metadata CSV name inside dataset-root.",
    )
    parser.add_argument("--seed", type=int, default=42, help="Random seed for generating GIS proxy values.")
    return parser.parse_args()


def build_metadata(dataset_root: str | Path, source_dir: str, metadata_file: str, seed: int = 42) -> Path:
    root = Path(dataset_root)
    source_root = root / source_dir
    metadata_path = root / metadata_file

    if not source_root.exists():
        raise FileNotFoundError(f"Source dataset folder not found: {source_root}")

    rng = np.random.default_rng(seed)
    thresholds = RiskThresholdConfig()
    rows: list[dict[str, str]] = []

    for raw_name, normalized_name in CLASS_MAPPING.items():
        class_dir = source_root / raw_name
        if not class_dir.exists():
            raise FileNotFoundError(f"Expected class folder not found: {class_dir}")

        for image_path in sorted(path for path in class_dir.iterdir() if path.is_file()):
            slope, elevation, rainfall = _generate_proxy_site_features(normalized_name, rng)
            risk_label = derive_risk_label(
                soil_type=normalized_name,
                slope=slope,
                elevation=elevation,
                rainfall=rainfall,
                thresholds=thresholds,
            )

            rows.append(
                {
                    "image_path": image_path.relative_to(root).as_posix(),
                    "soil_type": normalized_name,
                    "slope": f"{slope:.4f}",
                    "elevation": f"{elevation:.4f}",
                    "rainfall": f"{rainfall:.4f}",
                    "risk_label": risk_label,
                }
            )

    with metadata_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["image_path", "soil_type", "slope", "elevation", "rainfall", "risk_label"],
        )
        writer.writeheader()
        writer.writerows(rows)

    return metadata_path


def _generate_proxy_site_features(soil_type: str, rng: np.random.Generator) -> tuple[float, float, float]:
    """
    The Kaggle image dataset does not include GIS variables.
    These ranges create realistic proxy terrain/climate values so the fusion/risk models
    can be trained until real site measurements are available.
    """

    if soil_type == "alluvial":
        slope = rng.uniform(2.0, 9.0)
        elevation = rng.uniform(40.0, 160.0)
        rainfall = rng.uniform(140.0, 280.0)
    elif soil_type == "arid":
        slope = rng.uniform(3.0, 12.0)
        elevation = rng.uniform(80.0, 260.0)
        rainfall = rng.uniform(20.0, 90.0)
    elif soil_type == "black":
        slope = rng.uniform(2.0, 10.0)
        elevation = rng.uniform(100.0, 260.0)
        rainfall = rng.uniform(70.0, 180.0)
    elif soil_type == "laterite":
        slope = rng.uniform(5.0, 16.0)
        elevation = rng.uniform(120.0, 320.0)
        rainfall = rng.uniform(120.0, 260.0)
    elif soil_type == "mountain":
        slope = rng.uniform(14.0, 32.0)
        elevation = rng.uniform(280.0, 520.0)
        rainfall = rng.uniform(90.0, 240.0)
    elif soil_type == "red":
        slope = rng.uniform(4.0, 14.0)
        elevation = rng.uniform(100.0, 280.0)
        rainfall = rng.uniform(80.0, 190.0)
    elif soil_type == "yellow":
        slope = rng.uniform(4.0, 13.0)
        elevation = rng.uniform(90.0, 220.0)
        rainfall = rng.uniform(100.0, 220.0)
    else:
        slope = rng.uniform(4.0, 15.0)
        elevation = rng.uniform(60.0, 250.0)
        rainfall = rng.uniform(60.0, 200.0)

    return float(slope), float(elevation), float(rainfall)


def main() -> None:
    args = parse_args()
    metadata_path = build_metadata(
        dataset_root=args.dataset_root,
        source_dir=args.source_dir,
        metadata_file=args.metadata_file,
        seed=args.seed,
    )
    print(f"Metadata created at: {metadata_path}")


if __name__ == "__main__":
    main()
