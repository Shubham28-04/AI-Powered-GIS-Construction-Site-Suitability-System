from __future__ import annotations

import json
import pickle
import random
from pathlib import Path
from typing import Any

import numpy as np
import torch


def set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def ensure_directory(path: str | Path) -> Path:
    resolved = Path(path)
    resolved.mkdir(parents=True, exist_ok=True)
    return resolved


def save_pickle(payload: Any, file_path: str | Path) -> Path:
    destination = Path(file_path)
    ensure_directory(destination.parent)
    with destination.open("wb") as handle:
        pickle.dump(payload, handle)
    return destination


def load_pickle(file_path: str | Path) -> Any:
    with Path(file_path).open("rb") as handle:
        return pickle.load(handle)


def normalized_entropy(probabilities: np.ndarray) -> float:
    probs = np.clip(np.asarray(probabilities, dtype=np.float64), 1e-9, 1.0)
    if probs.size <= 1:
        return 0.0
    entropy = -np.sum(probs * np.log(probs))
    return float(entropy / np.log(probs.size))


def clamp(value: float, lower: float, upper: float) -> float:
    return max(lower, min(upper, value))


def pretty_json(payload: Any) -> str:
    return json.dumps(payload, indent=2, sort_keys=False)
