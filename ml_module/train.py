from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader, WeightedRandomSampler

if __package__ is None or __package__ == "":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
    from ml_module.agire import derive_risk_label
    from ml_module.cnn import SoilClassifierCNN, save_soil_classifier, train_soil_classifier
    from ml_module.config import ArtifactConfig, CNNTrainingConfig, ForestConfig, RISK_LABELS, RiskThresholdConfig
    from ml_module.data import LabelEncoder, SoilImageDataset, SoilRecord, load_records, split_records
    from ml_module.forest import RandomForestRiskModel
    from ml_module.fusion import MultiResolutionFusionModel
    from ml_module.sample_data import generate_synthetic_dataset
    from ml_module.utils import ensure_directory, save_pickle, set_seed
else:
    from .agire import derive_risk_label
    from .cnn import SoilClassifierCNN, save_soil_classifier, train_soil_classifier
    from .config import ArtifactConfig, CNNTrainingConfig, ForestConfig, RISK_LABELS, RiskThresholdConfig
    from .data import LabelEncoder, SoilImageDataset, SoilRecord, load_records, split_records
    from .forest import RandomForestRiskModel
    from .fusion import MultiResolutionFusionModel
    from .sample_data import generate_synthetic_dataset
    from .utils import ensure_directory, save_pickle, set_seed


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train the GIS construction suitability ML module.")
    parser.add_argument("--dataset-root", default="ml_module/demo_dataset", help="Root dataset directory.")
    parser.add_argument("--metadata", default=None, help="Optional metadata CSV path.")
    parser.add_argument("--output-dir", default="ml_module/artifacts", help="Directory to save trained artifacts.")
    parser.add_argument("--image-size", type=int, default=64, help="Resized input image size.")
    parser.add_argument("--epochs", type=int, default=10, help="CNN training epochs.")
    parser.add_argument("--batch-size", type=int, default=16, help="Mini-batch size.")
    parser.add_argument("--learning-rate", type=float, default=1e-3, help="CNN learning rate.")
    parser.add_argument("--val-split", type=float, default=0.2, help="Validation split fraction.")
    parser.add_argument("--seed", type=int, default=42, help="Random seed.")
    parser.add_argument("--generate-synthetic", action="store_true", help="Generate a synthetic demo dataset before training.")
    parser.add_argument("--samples-per-class", type=int, default=80, help="Synthetic samples per soil class.")
    parser.add_argument("--cpu", action="store_true", help="Force CPU training even if CUDA is available.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    set_seed(args.seed)

    dataset_root = Path(args.dataset_root)
    if args.generate_synthetic:
        generate_synthetic_dataset(
            output_dir=dataset_root,
            samples_per_class=args.samples_per_class,
            image_size=args.image_size,
            seed=args.seed,
        )

    thresholds = RiskThresholdConfig()
    artifact_config = ArtifactConfig()
    records = load_records(dataset_root, metadata_file=args.metadata)
    if not records:
        raise SystemExit("No dataset records were found. Provide a dataset or use --generate-synthetic.")

    _ensure_risk_labels(records, thresholds)
    label_encoder = LabelEncoder().fit(record.soil_type for record in records)
    train_records, val_records = split_records(records, val_split=args.val_split, seed=args.seed)
    if not train_records:
        raise SystemExit("Training split is empty. Increase dataset size or reduce validation split.")

    train_dataset = SoilImageDataset(train_records, label_encoder=label_encoder, image_size=args.image_size, augment=True)
    val_dataset = SoilImageDataset(val_records, label_encoder=label_encoder, image_size=args.image_size) if val_records else None

    sample_weights = _build_sample_weights(train_records, label_encoder)
    sampler = WeightedRandomSampler(
        weights=torch.tensor(sample_weights, dtype=torch.double),
        num_samples=len(sample_weights),
        replacement=True,
    )

    train_loader = DataLoader(train_dataset, batch_size=args.batch_size, sampler=sampler, num_workers=0)
    val_loader = DataLoader(val_dataset, batch_size=args.batch_size, shuffle=False, num_workers=0) if val_dataset else None

    device = "cuda" if torch.cuda.is_available() and not args.cpu else "cpu"
    cnn_config = CNNTrainingConfig(
        epochs=args.epochs,
        batch_size=args.batch_size,
        learning_rate=args.learning_rate,
    )

    soil_model = SoilClassifierCNN(num_classes=len(label_encoder), image_size=args.image_size)
    class_weights = _build_class_weights(train_records, label_encoder)
    history = train_soil_classifier(
        model=soil_model,
        train_loader=train_loader,
        val_loader=val_loader,
        config=cnn_config,
        class_weights=class_weights,
        device=device,
    )

    fusion_model = MultiResolutionFusionModel().fit(train_records, label_encoder=label_encoder)
    x_train = fusion_model.transform_records(train_records, label_encoder=label_encoder)
    x_val = fusion_model.transform_records(val_records, label_encoder=label_encoder) if val_records else np.empty((0, x_train.shape[1]))
    y_train = np.array([RISK_LABELS.index(record.risk_label or "Low") for record in train_records], dtype=np.int32)
    y_val = np.array([RISK_LABELS.index(record.risk_label or "Low") for record in val_records], dtype=np.int32)

    forest_config = ForestConfig(seed=args.seed)
    risk_model = RandomForestRiskModel(
        n_estimators=forest_config.n_estimators,
        max_depth=forest_config.max_depth,
        min_samples_split=forest_config.min_samples_split,
        min_samples_leaf=forest_config.min_samples_leaf,
        max_features=forest_config.max_features,
        bootstrap_fraction=forest_config.bootstrap_fraction,
        seed=forest_config.seed,
    )
    risk_model.fit(x_train, y_train, class_names=RISK_LABELS)

    output_dir = ensure_directory(args.output_dir)
    save_soil_classifier(
        model=soil_model,
        file_path=output_dir / artifact_config.soil_cnn_file,
        image_size=args.image_size,
        class_names=label_encoder.classes_,
        training_config=cnn_config,
    )
    save_pickle(label_encoder, output_dir / artifact_config.soil_label_file)
    save_pickle(fusion_model, output_dir / artifact_config.fusion_file)
    save_pickle(risk_model, output_dir / artifact_config.risk_file)
    save_pickle(
        {
            "image_size": args.image_size,
            "thresholds": thresholds,
            "risk_labels": RISK_LABELS,
        },
        output_dir / artifact_config.config_file,
    )

    risk_val_accuracy = 0.0
    if len(y_val):
        predictions = risk_model.predict(x_val)
        risk_val_accuracy = float((predictions == y_val).mean())

    history_path = output_dir / "training_history.json"
    history_path.write_text(json.dumps(history, indent=2), encoding="utf-8")

    print("Training complete.")
    print(f"Dataset root: {dataset_root}")
    print(f"Artifacts saved to: {output_dir}")
    print(f"Soil classes: {', '.join(label_encoder.classes_)}")
    print(f"Final CNN train accuracy: {history['train_accuracy'][-1]:.4f}")
    if history["val_accuracy"]:
        print(f"Final CNN validation accuracy: {history['val_accuracy'][-1]:.4f}")
    print(f"Best CNN validation accuracy: {float(history.get('best_val_accuracy', 0.0)):.4f}")
    print(f"Risk model validation accuracy: {risk_val_accuracy:.4f}")


def _ensure_risk_labels(records: list[SoilRecord], thresholds: RiskThresholdConfig) -> None:
    for record in records:
        if not record.risk_label:
            record.risk_label = derive_risk_label(
                soil_type=record.soil_type,
                slope=record.slope,
                elevation=record.elevation,
                rainfall=record.rainfall,
                thresholds=thresholds,
            )


def _build_class_weights(records: list[SoilRecord], label_encoder: LabelEncoder) -> torch.Tensor:
    encoded = np.array(label_encoder.transform(record.soil_type for record in records), dtype=np.int32)
    counts = np.bincount(encoded, minlength=len(label_encoder)).astype(np.float32)
    counts[counts == 0.0] = 1.0
    inverse_frequency = counts.sum() / (len(counts) * counts)
    return torch.tensor(inverse_frequency, dtype=torch.float32)


def _build_sample_weights(records: list[SoilRecord], label_encoder: LabelEncoder) -> np.ndarray:
    encoded = np.array(label_encoder.transform(record.soil_type for record in records), dtype=np.int32)
    counts = np.bincount(encoded, minlength=len(label_encoder)).astype(np.float32)
    counts[counts == 0.0] = 1.0
    weights = 1.0 / counts[encoded]
    return weights / weights.mean()


if __name__ == "__main__":
    main()
