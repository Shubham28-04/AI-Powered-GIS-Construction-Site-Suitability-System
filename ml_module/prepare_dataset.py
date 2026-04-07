from __future__ import annotations

import argparse
import csv
import shutil
import sys
from pathlib import Path

if __package__ is None or __package__ == "":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
    from ml_module.agire import derive_risk_label
    from ml_module.config import DataConfig, RiskThresholdConfig
    from ml_module.utils import ensure_directory
else:
    from .agire import derive_risk_label
    from .config import DataConfig, RiskThresholdConfig
    from .utils import ensure_directory


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build a standardized GIS construction dataset from raw soil images and a features CSV."
    )
    parser.add_argument("--image-root", required=True, help="Root folder that contains raw soil images.")
    parser.add_argument("--features-csv", required=True, help="CSV containing image path, soil type, slope, elevation, and rainfall.")
    parser.add_argument("--output-dir", default="ml_module/real_dataset", help="Destination dataset directory.")
    parser.add_argument("--copy-images", action="store_true", help="Copy images into output_dir/images/<soil_type>/ for a self-contained dataset.")
    parser.add_argument("--derive-risk-labels", action="store_true", help="Fill missing risk_label values using AGIRE heuristics.")
    parser.add_argument("--image-column", default="image_path", help="Column name for the image path.")
    parser.add_argument("--soil-column", default="soil_type", help="Column name for the soil label.")
    parser.add_argument("--slope-column", default="slope", help="Column name for the slope value.")
    parser.add_argument("--elevation-column", default="elevation", help="Column name for the elevation value.")
    parser.add_argument("--rainfall-column", default="rainfall", help="Column name for the rainfall value.")
    parser.add_argument("--risk-column", default="risk_label", help="Optional column name for the risk label.")
    parser.add_argument("--site-id-column", default="site_id", help="Optional column name for the site identifier.")
    parser.add_argument("--x-column", default="x", help="Optional column name for the x or longitude value.")
    parser.add_argument("--y-column", default="y", help="Optional column name for the y or latitude value.")
    return parser.parse_args()


def prepare_dataset(
    image_root: str | Path,
    features_csv: str | Path,
    output_dir: str | Path,
    copy_images: bool = False,
    derive_risk_labels: bool = False,
    image_column: str = "image_path",
    soil_column: str = "soil_type",
    slope_column: str = "slope",
    elevation_column: str = "elevation",
    rainfall_column: str = "rainfall",
    risk_column: str = "risk_label",
    site_id_column: str = "site_id",
    x_column: str = "x",
    y_column: str = "y",
) -> Path:
    image_root_path = Path(image_root)
    features_path = Path(features_csv)
    output_root = ensure_directory(output_dir)
    metadata_path = output_root / DataConfig().metadata_filename
    thresholds = RiskThresholdConfig()

    if not features_path.exists():
        raise FileNotFoundError(f"Features CSV not found: {features_path}")
    if not image_root_path.exists():
        raise FileNotFoundError(f"Image root not found: {image_root_path}")

    standardized_rows: list[dict[str, str]] = []

    with features_path.open("r", newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            raise ValueError("The features CSV is missing a header row.")

        for line_number, row in enumerate(reader, start=2):
            image_token = _require_value(row, image_column, line_number)
            soil_type = _require_value(row, soil_column, line_number)
            slope = _require_float(row, slope_column, line_number)
            elevation = _require_float(row, elevation_column, line_number)
            rainfall = _require_float(row, rainfall_column, line_number)

            source_image_path = _resolve_image_path(
                image_token=image_token,
                image_root=image_root_path,
                csv_parent=features_path.parent,
            )

            stored_image_path = source_image_path.resolve().as_posix()
            if copy_images:
                destination_dir = ensure_directory(output_root / "images" / _normalize_folder_name(soil_type))
                destination_path = _build_unique_destination(destination_dir, source_image_path.name)
                shutil.copy2(source_image_path, destination_path)
                stored_image_path = destination_path.relative_to(output_root).as_posix()

            risk_label = (row.get(risk_column) or "").strip()
            if not risk_label and derive_risk_labels:
                risk_label = derive_risk_label(
                    soil_type=soil_type,
                    slope=slope,
                    elevation=elevation,
                    rainfall=rainfall,
                    thresholds=thresholds,
                )

            standardized_rows.append(
                {
                    "image_path": stored_image_path,
                    "soil_type": soil_type,
                    "slope": f"{slope:.6f}",
                    "elevation": f"{elevation:.6f}",
                    "rainfall": f"{rainfall:.6f}",
                    "risk_label": risk_label,
                    "site_id": (row.get(site_id_column) or "").strip(),
                    "x": _optional_float_text(row.get(x_column)),
                    "y": _optional_float_text(row.get(y_column)),
                }
            )

    with metadata_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["image_path", "soil_type", "slope", "elevation", "rainfall", "risk_label", "site_id", "x", "y"],
        )
        writer.writeheader()
        writer.writerows(standardized_rows)

    return output_root


def _require_value(row: dict[str, str], column_name: str, line_number: int) -> str:
    value = (row.get(column_name) or "").strip()
    if not value:
        raise ValueError(f"Missing required value in column '{column_name}' at CSV line {line_number}.")
    return value


def _require_float(row: dict[str, str], column_name: str, line_number: int) -> float:
    value = _require_value(row, column_name, line_number)
    try:
        return float(value)
    except ValueError as exc:
        raise ValueError(f"Invalid float in column '{column_name}' at CSV line {line_number}: {value!r}") from exc


def _optional_float_text(value: str | None) -> str:
    stripped = (value or "").strip()
    if not stripped:
        return ""
    return f"{float(stripped):.6f}"


def _resolve_image_path(image_token: str, image_root: Path, csv_parent: Path) -> Path:
    raw_path = Path(image_token)
    candidates = []

    if raw_path.is_absolute():
        candidates.append(raw_path)
    else:
        candidates.append(csv_parent / raw_path)
        candidates.append(image_root / raw_path)

    for candidate in candidates:
        if candidate.exists():
            return candidate

    if len(raw_path.parts) == 1:
        matches = list(image_root.rglob(raw_path.name))
        if len(matches) == 1:
            return matches[0]
        if len(matches) > 1:
            raise ValueError(
                f"Image name '{raw_path.name}' matched multiple files under {image_root}. "
                "Use a more specific relative path in the CSV."
            )

    raise FileNotFoundError(f"Could not resolve image path: {image_token}")


def _normalize_folder_name(label: str) -> str:
    normalized = label.strip().lower().replace(" ", "_")
    return "".join(character for character in normalized if character.isalnum() or character in {"_", "-"})


def _build_unique_destination(destination_dir: Path, file_name: str) -> Path:
    candidate = destination_dir / file_name
    if not candidate.exists():
        return candidate

    stem = candidate.stem
    suffix = candidate.suffix
    for index in range(1, 10_000):
        variant = destination_dir / f"{stem}_{index:03d}{suffix}"
        if not variant.exists():
            return variant

    raise RuntimeError(f"Could not create a unique destination for {file_name!r}.")


def main() -> None:
    args = parse_args()
    dataset_path = prepare_dataset(
        image_root=args.image_root,
        features_csv=args.features_csv,
        output_dir=args.output_dir,
        copy_images=args.copy_images,
        derive_risk_labels=args.derive_risk_labels,
        image_column=args.image_column,
        soil_column=args.soil_column,
        slope_column=args.slope_column,
        elevation_column=args.elevation_column,
        rainfall_column=args.rainfall_column,
        risk_column=args.risk_column,
        site_id_column=args.site_id_column,
        x_column=args.x_column,
        y_column=args.y_column,
    )
    print(f"Prepared dataset saved to: {dataset_path}")
    print(f"Metadata file: {dataset_path / DataConfig().metadata_filename}")


if __name__ == "__main__":
    main()
