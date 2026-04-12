from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
from typing import Any

import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader

from .config import CNNTrainingConfig
from .utils import ensure_directory


class SoilClassifierCNN(nn.Module):
    """Compact CNN for soil texture classification."""

    def __init__(self, num_classes: int, image_size: int = 64) -> None:
        super().__init__()
        self.image_size = image_size
        self.features = nn.Sequential(
            nn.Conv2d(3, 16, kernel_size=3, padding=1),
            nn.BatchNorm2d(16),
            nn.ReLU(),
            nn.MaxPool2d(2),
            nn.Conv2d(16, 32, kernel_size=3, padding=1),
            nn.BatchNorm2d(32),
            nn.ReLU(),
            nn.MaxPool2d(2),
            nn.Conv2d(32, 64, kernel_size=3, padding=1),
            nn.BatchNorm2d(64),
            nn.ReLU(),
            nn.MaxPool2d(2),
        )

        with torch.no_grad():
            dummy = torch.zeros(1, 3, image_size, image_size)
            flattened_size = self.features(dummy).reshape(1, -1).shape[1]

        self.classifier = nn.Sequential(
            nn.Flatten(),
            nn.Linear(flattened_size, 128),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(128, num_classes),
        )

    def forward(self, inputs: torch.Tensor) -> torch.Tensor:
        features = self.features(inputs)
        return self.classifier(features)


def train_soil_classifier(
    model: SoilClassifierCNN,
    train_loader: DataLoader[tuple[torch.Tensor, int]],
    val_loader: DataLoader[tuple[torch.Tensor, int]] | None,
    config: CNNTrainingConfig,
    class_weights: torch.Tensor | None = None,
    device: str = "cpu",
) -> dict[str, list[float]]:
    optimizer = torch.optim.Adam(
        model.parameters(),
        lr=config.learning_rate,
        weight_decay=config.weight_decay,
    )
    criterion = nn.CrossEntropyLoss(weight=class_weights.to(device) if class_weights is not None else None)
    model.to(device)

    history = {"train_loss": [], "train_accuracy": [], "val_loss": [], "val_accuracy": []}
    best_score = float("-inf")
    best_state = {key: value.detach().cpu().clone() for key, value in model.state_dict().items()}

    for _epoch in range(config.epochs):
        model.train()
        running_loss = 0.0
        correct = 0
        total = 0

        for images, labels in train_loader:
            images = images.to(device)
            labels = labels.to(device)

            optimizer.zero_grad(set_to_none=True)
            logits = model(images)
            loss = criterion(logits, labels)
            loss.backward()
            optimizer.step()

            running_loss += float(loss.item()) * images.size(0)
            predictions = logits.argmax(dim=1)
            correct += int((predictions == labels).sum().item())
            total += int(labels.size(0))

        history["train_loss"].append(running_loss / max(total, 1))
        history["train_accuracy"].append(correct / max(total, 1))

        if val_loader is None:
            history["val_loss"].append(0.0)
            history["val_accuracy"].append(0.0)
            if history["train_accuracy"][-1] > best_score:
                best_score = float(history["train_accuracy"][-1])
                best_state = {key: value.detach().cpu().clone() for key, value in model.state_dict().items()}
            continue

        val_loss, val_accuracy = evaluate_soil_classifier(model, val_loader, device=device)
        history["val_loss"].append(val_loss)
        history["val_accuracy"].append(val_accuracy)
        if val_accuracy >= best_score:
            best_score = float(val_accuracy)
            best_state = {key: value.detach().cpu().clone() for key, value in model.state_dict().items()}

    model.load_state_dict(best_state)

    return history


def evaluate_soil_classifier(
    model: SoilClassifierCNN,
    data_loader: DataLoader[tuple[torch.Tensor, int]],
    device: str = "cpu",
) -> tuple[float, float]:
    model.eval()
    criterion = nn.CrossEntropyLoss()
    running_loss = 0.0
    correct = 0
    total = 0

    with torch.no_grad():
        for images, labels in data_loader:
            images = images.to(device)
            labels = labels.to(device)
            logits = model(images)
            loss = criterion(logits, labels)
            running_loss += float(loss.item()) * images.size(0)
            predictions = logits.argmax(dim=1)
            correct += int((predictions == labels).sum().item())
            total += int(labels.size(0))

    return running_loss / max(total, 1), correct / max(total, 1)


def predict_soil_probabilities(
    model: SoilClassifierCNN,
    image_tensor: torch.Tensor,
    device: str = "cpu",
) -> np.ndarray:
    model.eval()
    with torch.no_grad():
        logits = model(image_tensor.unsqueeze(0).to(device))
        probabilities = torch.softmax(logits, dim=1).cpu().numpy()[0]
    return probabilities.astype(np.float32)


def save_soil_classifier(
    model: SoilClassifierCNN,
    file_path: str | Path,
    image_size: int,
    class_names: list[str],
    training_config: CNNTrainingConfig | None = None,
) -> Path:
    destination = Path(file_path)
    ensure_directory(destination.parent)
    bundle: dict[str, Any] = {
        "state_dict": model.state_dict(),
        "image_size": image_size,
        "class_names": list(class_names),
    }
    if training_config is not None:
        bundle["training_config"] = asdict(training_config)
    torch.save(bundle, destination)
    return destination


def load_soil_classifier(file_path: str | Path, device: str = "cpu") -> tuple[SoilClassifierCNN, dict[str, Any]]:
    bundle = torch.load(file_path, map_location=device)
    model = SoilClassifierCNN(num_classes=len(bundle["class_names"]), image_size=int(bundle["image_size"]))
    model.load_state_dict(bundle["state_dict"])
    model.to(device)
    model.eval()
    return model, bundle
