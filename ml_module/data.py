from __future__ import annotations

import csv
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import numpy as np
import torch
from torch.utils.data import Dataset

from .config import DataConfig

try:
    from PIL import Image
except ImportError:  # pragma: no cover - optional dependency
    Image = None


ALLOWED_IMAGE_SUFFIXES = {
    ".bmp",
    ".gif",
    ".jpeg",
    ".jpg",
    ".npy",
    ".pgm",
    ".png",
    ".ppm",
}


@dataclass
class SoilRecord:
    image_path: Path
    soil_type: str
    slope: float = 0.0
    elevation: float = 0.0
    rainfall: float = 0.0
    risk_label: str | None = None
    site_id: str | None = None
    x: float | None = None
    y: float | None = None


class LabelEncoder:
    """Simple label encoder so the module stays dependency-light."""

    def __init__(self) -> None:
        self.classes_: list[str] = []
        self.label_to_index: dict[str, int] = {}

    def fit(self, labels: Iterable[str]) -> "LabelEncoder":
        normalized = sorted({str(label).strip() for label in labels})
        self.classes_ = normalized
        self.label_to_index = {label: index for index, label in enumerate(self.classes_)}
        return self

    def transform(self, labels: Iterable[str]) -> list[int]:
        return [self.label_to_index[str(label).strip()] for label in labels]

    def inverse_transform(self, indices: Iterable[int]) -> list[str]:
        return [self.classes_[int(index)] for index in indices]

    def one_hot(self, label: str) -> np.ndarray:
        vector = np.zeros(len(self.classes_), dtype=np.float32)
        vector[self.label_to_index[str(label).strip()]] = 1.0
        return vector

    def __len__(self) -> int:
        return len(self.classes_)


def load_records(dataset_root: str | Path, metadata_file: str | Path | None = None) -> list[SoilRecord]:
    root = Path(dataset_root)
    metadata_path = Path(metadata_file) if metadata_file else root / DataConfig().metadata_filename
    if metadata_path.exists():
        return _load_records_from_metadata(root, metadata_path)
    return _load_records_from_folders(root)


def split_records(
    records: list[SoilRecord],
    val_split: float = 0.2,
    seed: int = 42,
) -> tuple[list[SoilRecord], list[SoilRecord]]:
    if not records:
        return [], []
    if val_split <= 0 or len(records) < 2:
        return list(records), []

    rng = np.random.default_rng(seed)
    grouped: dict[str, list[SoilRecord]] = defaultdict(list)
    for record in records:
        grouped[record.soil_type].append(record)

    train_records: list[SoilRecord] = []
    val_records: list[SoilRecord] = []

    for group in grouped.values():
        shuffled = list(group)
        rng.shuffle(shuffled)
        val_count = max(1, int(round(len(shuffled) * val_split))) if len(shuffled) > 2 else 1
        val_records.extend(shuffled[:val_count])
        train_records.extend(shuffled[val_count:])

    if not train_records:
        train_records, val_records = val_records[:-1], val_records[-1:]

    return train_records, val_records


class SoilImageDataset(Dataset[tuple[torch.Tensor, int]]):
    def __init__(
        self,
        records: list[SoilRecord],
        label_encoder: LabelEncoder,
        image_size: int = 64,
        augment: bool = False,
    ) -> None:
        self.records = records
        self.label_encoder = label_encoder
        self.image_size = image_size
        self.augment = augment

    def __len__(self) -> int:
        return len(self.records)

    def __getitem__(self, index: int) -> tuple[torch.Tensor, int]:
        record = self.records[index]
        image = load_image_array(record.image_path, image_size=self.image_size)
        if self.augment:
            image = self._augment_image(image)
        tensor = torch.from_numpy(np.transpose(image, (2, 0, 1))).float()
        label = self.label_encoder.transform([record.soil_type])[0]
        return tensor, label

    def _augment_image(self, image: np.ndarray) -> np.ndarray:
        augmented = image.copy()

        if np.random.rand() < 0.5:
            augmented = np.flip(augmented, axis=1)
        if np.random.rand() < 0.2:
            augmented = np.flip(augmented, axis=0)

        rotation_count = int(np.random.randint(0, 4))
        if rotation_count:
            augmented = np.rot90(augmented, k=rotation_count).copy()

        brightness = float(np.random.uniform(0.9, 1.1))
        contrast = float(np.random.uniform(0.9, 1.1))
        mean = augmented.mean(axis=(0, 1), keepdims=True)
        augmented = (augmented - mean) * contrast + mean
        augmented = augmented * brightness

        noise_scale = float(np.random.uniform(0.0, 0.02))
        if noise_scale > 0:
            augmented = augmented + np.random.normal(0.0, noise_scale, size=augmented.shape).astype(np.float32)

        return np.clip(augmented, 0.0, 1.0).astype(np.float32)


def load_image_array(image_path: str | Path, image_size: int = 64) -> np.ndarray:
    path = Path(image_path)
    suffix = path.suffix.lower()

    if suffix == ".npy":
        array = np.load(path)
    elif suffix in {".pgm", ".ppm"}:
        array = _load_portable_anymap(path)
    else:
        array = _load_with_optional_pillow(path, image_size=image_size)

    array = _ensure_three_channels(array)
    if array.shape[0] != image_size or array.shape[1] != image_size:
        array = _resize_nearest(array, image_size, image_size)
    array = array.astype(np.float32)
    if array.max() > 1.0:
        array /= 255.0
    return np.clip(array, 0.0, 1.0)


def _load_records_from_metadata(dataset_root: Path, metadata_path: Path) -> list[SoilRecord]:
    records: list[SoilRecord] = []
    with metadata_path.open("r", newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            image_path_value = (row.get("image_path") or row.get("image") or "").strip()
            if not image_path_value:
                continue

            candidates = [
                metadata_path.parent / image_path_value,
                dataset_root / image_path_value,
            ]
            image_path = next((candidate for candidate in candidates if candidate.exists()), candidates[0])

            records.append(
                SoilRecord(
                    image_path=image_path,
                    soil_type=(row.get("soil_type") or row.get("soil_class") or "unknown").strip(),
                    slope=_safe_float(row.get("slope"), 0.0),
                    elevation=_safe_float(row.get("elevation"), 0.0),
                    rainfall=_safe_float(row.get("rainfall"), 0.0),
                    risk_label=(row.get("risk_label") or "").strip() or None,
                    site_id=(row.get("site_id") or "").strip() or None,
                    x=_safe_float(row.get("x"), None),
                    y=_safe_float(row.get("y"), None),
                )
            )
    return records


def _load_records_from_folders(dataset_root: Path) -> list[SoilRecord]:
    image_root = dataset_root / "images"
    if not image_root.exists():
        image_root = dataset_root

    records: list[SoilRecord] = []
    for class_dir in sorted(path for path in image_root.iterdir() if path.is_dir()):
        soil_type = class_dir.name.strip()
        for image_path in sorted(class_dir.iterdir()):
            if image_path.suffix.lower() not in ALLOWED_IMAGE_SUFFIXES:
                continue
            records.append(SoilRecord(image_path=image_path, soil_type=soil_type))
    return records


def _load_with_optional_pillow(image_path: Path, image_size: int) -> np.ndarray:
    if Image is None:
        raise RuntimeError(
            "Pillow is required to read PNG/JPG soil images. "
            "Either install Pillow or provide `.npy`, `.pgm`, or `.ppm` inputs."
        )
    image = Image.open(image_path).convert("RGB")
    image = image.resize((image_size, image_size), Image.Resampling.BILINEAR)
    return np.asarray(image, dtype=np.float32)


def _ensure_three_channels(array: np.ndarray) -> np.ndarray:
    if array.ndim == 2:
        return np.repeat(array[..., None], repeats=3, axis=2)
    if array.ndim == 3 and array.shape[2] == 1:
        return np.repeat(array, repeats=3, axis=2)
    if array.ndim == 3 and array.shape[2] >= 3:
        return array[..., :3]
    raise ValueError(f"Unsupported image shape: {array.shape}")


def _resize_nearest(array: np.ndarray, height: int, width: int) -> np.ndarray:
    source_height, source_width = array.shape[:2]
    if source_height == height and source_width == width:
        return array

    y_indices = np.clip(np.round(np.linspace(0, source_height - 1, height)).astype(int), 0, source_height - 1)
    x_indices = np.clip(np.round(np.linspace(0, source_width - 1, width)).astype(int), 0, source_width - 1)
    return array[y_indices][:, x_indices]


def _load_portable_anymap(image_path: Path) -> np.ndarray:
    with image_path.open("rb") as handle:
        magic = handle.readline().strip()
        if magic not in {b"P2", b"P3", b"P5", b"P6"}:
            raise ValueError(f"Unsupported portable anymap format: {magic!r}")

        tokens: list[bytes] = []
        while len(tokens) < 3:
            line = handle.readline()
            if not line:
                break
            stripped = line.strip()
            if not stripped or stripped.startswith(b"#"):
                continue
            tokens.extend(stripped.split())

        width, height, max_value = (int(tokens[0]), int(tokens[1]), int(tokens[2]))
        channels = 1 if magic in {b"P2", b"P5"} else 3

        if magic in {b"P2", b"P3"}:
            values: list[int] = []
            for line in handle:
                stripped = line.strip()
                if not stripped or stripped.startswith(b"#"):
                    continue
                values.extend(int(value) for value in stripped.split())
            data = np.array(values, dtype=np.float32)
        else:
            raw = handle.read()
            dtype = np.uint8 if max_value < 256 else ">u2"
            data = np.frombuffer(raw, dtype=dtype).astype(np.float32)

        expected = width * height * channels
        if data.size < expected:
            raise ValueError(f"Incomplete image data in {image_path}")

        data = data[:expected].reshape((height, width, channels))
        data = data / float(max_value if max_value > 0 else 255)
        return data


def _safe_float(value: str | None, default: float | None) -> float | None:
    if value is None or str(value).strip() == "":
        return default
    return float(value)
