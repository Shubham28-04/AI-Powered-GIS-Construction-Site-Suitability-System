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
    from ml_module.utils import ensure_directory, set_seed
else:
    from .agire import derive_risk_label
    from .config import RiskThresholdConfig
    from .utils import ensure_directory, set_seed


SOIL_CLASSES = ("clay", "sandy", "loamy", "rocky")


def generate_synthetic_dataset(
    output_dir: str | Path,
    samples_per_class: int = 80,
    image_size: int = 64,
    seed: int = 42,
) -> Path:
    set_seed(seed)
    rng = np.random.default_rng(seed)
    root = Path(output_dir)
    image_root = ensure_directory(root / "images")
    thresholds = RiskThresholdConfig()

    metadata_rows: list[dict[str, str | float]] = []

    for soil_type in SOIL_CLASSES:
        class_dir = ensure_directory(image_root / soil_type)
        for index in range(samples_per_class):
            image = _generate_soil_texture(soil_type, image_size, rng)
            image_path = class_dir / f"{soil_type}_{index:03d}.npy"
            np.save(image_path, image.astype(np.float32))

            slope, elevation, rainfall = _generate_site_features(soil_type, rng)
            risk_label = derive_risk_label(
                soil_type=soil_type,
                slope=slope,
                elevation=elevation,
                rainfall=rainfall,
                thresholds=thresholds,
            )

            metadata_rows.append(
                {
                    "image_path": str(image_path.relative_to(root)),
                    "soil_type": soil_type,
                    "slope": round(slope, 2),
                    "elevation": round(elevation, 2),
                    "rainfall": round(rainfall, 2),
                    "risk_label": risk_label,
                }
            )

    metadata_path = root / "metadata.csv"
    with metadata_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["image_path", "soil_type", "slope", "elevation", "rainfall", "risk_label"],
        )
        writer.writeheader()
        writer.writerows(metadata_rows)

    return root


def _generate_site_features(soil_type: str, rng: np.random.Generator) -> tuple[float, float, float]:
    if soil_type == "loamy":
        slope = rng.uniform(3, 12)
        elevation = rng.uniform(80, 240)
        rainfall = rng.uniform(60, 180)
    elif soil_type == "sandy":
        slope = rng.uniform(4, 16)
        elevation = rng.uniform(40, 180)
        rainfall = rng.uniform(40, 170)
    elif soil_type == "clay":
        slope = rng.uniform(6, 20)
        elevation = rng.uniform(30, 170)
        rainfall = rng.uniform(120, 280)
    else:
        slope = rng.uniform(10, 28)
        elevation = rng.uniform(120, 420)
        rainfall = rng.uniform(60, 220)

    return slope, elevation, rainfall


def _generate_soil_texture(soil_type: str, image_size: int, rng: np.random.Generator) -> np.ndarray:
    base_noise = rng.normal(0.0, 1.0, size=(image_size, image_size))
    smooth_noise = _smooth_noise(base_noise, passes=6)
    sharp_noise = rng.normal(0.0, 1.0, size=(image_size, image_size))
    coarse_noise = _smooth_noise(rng.normal(0.0, 1.0, size=(image_size, image_size)), passes=10)

    if soil_type == "clay":
        texture = 0.8 * smooth_noise + 0.2 * coarse_noise
        color = np.array([0.58, 0.38, 0.30], dtype=np.float32)
    elif soil_type == "sandy":
        texture = 0.35 * smooth_noise + 0.65 * sharp_noise
        color = np.array([0.82, 0.72, 0.50], dtype=np.float32)
    elif soil_type == "loamy":
        texture = 0.55 * smooth_noise + 0.25 * sharp_noise + 0.20 * coarse_noise
        color = np.array([0.42, 0.30, 0.20], dtype=np.float32)
    else:
        mask = (coarse_noise > np.quantile(coarse_noise, 0.72)).astype(np.float32)
        texture = 0.4 * smooth_noise + 0.25 * sharp_noise + 1.1 * mask
        color = np.array([0.50, 0.50, 0.52], dtype=np.float32)

    texture = (texture - texture.min()) / (texture.max() - texture.min() + 1e-8)
    channel_offsets = np.array([0.10, 0.03, -0.02], dtype=np.float32)
    image = color + texture[..., None] * channel_offsets
    image += rng.normal(0.0, 0.03, size=image.shape)
    return np.clip(image, 0.0, 1.0)


def _smooth_noise(noise: np.ndarray, passes: int) -> np.ndarray:
    result = noise.copy()
    for _ in range(passes):
        result = (
            result
            + np.roll(result, 1, axis=0)
            + np.roll(result, -1, axis=0)
            + np.roll(result, 1, axis=1)
            + np.roll(result, -1, axis=1)
        ) / 5.0
    return result


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate a synthetic soil dataset for smoke testing.")
    parser.add_argument("--output-dir", default="ml_module/demo_dataset", help="Directory to create the dataset in.")
    parser.add_argument("--samples-per-class", type=int, default=80, help="Number of samples per soil class.")
    parser.add_argument("--image-size", type=int, default=64, help="Generated image size.")
    parser.add_argument("--seed", type=int, default=42, help="Random seed.")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    dataset_path = generate_synthetic_dataset(
        output_dir=args.output_dir,
        samples_per_class=args.samples_per_class,
        image_size=args.image_size,
        seed=args.seed,
    )
    print(f"Synthetic dataset created at: {dataset_path}")


if __name__ == "__main__":
    main()
