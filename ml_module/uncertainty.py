from __future__ import annotations

import numpy as np

from .utils import clamp, normalized_entropy


def compute_confidence_score(soil_probabilities: np.ndarray, risk_probabilities: np.ndarray) -> float:
    soil_probs = np.asarray(soil_probabilities, dtype=np.float32)
    risk_probs = np.asarray(risk_probabilities, dtype=np.float32)

    soil_confidence = float(soil_probs.max()) if soil_probs.size else 0.0
    risk_confidence = float(risk_probs.max()) if risk_probs.size else 0.0
    soil_entropy = normalized_entropy(soil_probs) if soil_probs.size else 1.0
    risk_entropy = normalized_entropy(risk_probs) if risk_probs.size else 1.0

    entropy_penalty = 0.30 * ((soil_entropy + risk_entropy) / 2.0)
    raw_confidence = (0.55 * soil_confidence + 0.45 * risk_confidence) * (1.0 - entropy_penalty)
    return clamp(raw_confidence, 0.0, 1.0)


def build_uncertainty_note(confidence_score: float) -> str:
    if confidence_score < 0.45:
        return "Low confidence: collect additional field samples or higher-resolution imagery before construction approval."
    if confidence_score < 0.65:
        return "Moderate confidence: recommendation is usable, but a secondary geotechnical survey is advised."
    return "High confidence: prediction probabilities are concentrated and suitable for preliminary planning."
