from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

import torch
from torch import nn
from torch.nn.utils import prune

if __package__ is None or __package__ == "":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
    from ml_module.cnn import load_soil_classifier, save_soil_classifier
    from ml_module.config import ArtifactConfig
else:
    from .cnn import load_soil_classifier, save_soil_classifier
    from .config import ArtifactConfig


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Prune the saved CNN artifacts for lower-resource inference.")
    parser.add_argument("--model-dir", default="ml_module/artifacts", help="Directory containing existing trained artifacts.")
    parser.add_argument("--output-dir", default="ml_module/artifacts_optimized", help="Destination directory for optimized artifacts.")
    parser.add_argument("--prune-amount", type=float, default=0.20, help="Fraction of weights to prune from Conv2d and Linear layers.")
    parser.add_argument("--device", default="cpu", choices=["cpu", "cuda"], help="Device used when loading the model.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    artifact_config = ArtifactConfig()
    model_dir = Path(args.model_dir)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    model, bundle = load_soil_classifier(model_dir / artifact_config.soil_cnn_file, device=args.device)
    before_zeros, before_total = _count_zero_weights(model)

    for module in model.modules():
        if isinstance(module, (nn.Conv2d, nn.Linear)):
            prune.l1_unstructured(module, name="weight", amount=args.prune_amount)
            prune.remove(module, "weight")

    after_zeros, after_total = _count_zero_weights(model)

    save_soil_classifier(
        model=model,
        file_path=output_dir / artifact_config.soil_cnn_file,
        image_size=int(bundle["image_size"]),
        class_names=list(bundle["class_names"]),
    )

    for file_name in (
        artifact_config.soil_label_file,
        artifact_config.fusion_file,
        artifact_config.risk_file,
        artifact_config.config_file,
    ):
        shutil.copy2(model_dir / file_name, output_dir / file_name)

    history_source = model_dir / "training_history.json"
    if history_source.exists():
        shutil.copy2(history_source, output_dir / history_source.name)

    report = {
        "prune_amount": args.prune_amount,
        "weight_zero_ratio_before": round(before_zeros / max(before_total, 1), 4),
        "weight_zero_ratio_after": round(after_zeros / max(after_total, 1), 4),
        "total_weights": before_total,
    }
    (output_dir / "optimization_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    print("Optimization complete.")
    print(f"Source artifacts: {model_dir}")
    print(f"Optimized artifacts: {output_dir}")
    print(f"Zero ratio before pruning: {report['weight_zero_ratio_before']:.4f}")
    print(f"Zero ratio after pruning: {report['weight_zero_ratio_after']:.4f}")


def _count_zero_weights(model: nn.Module) -> tuple[int, int]:
    zeros = 0
    total = 0
    for parameter in model.parameters():
        if parameter.ndim == 0:
            continue
        tensor = parameter.detach().cpu()
        zeros += int((tensor == 0).sum().item())
        total += int(tensor.numel())
    return zeros, total


if __name__ == "__main__":
    main()
