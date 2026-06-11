from __future__ import annotations

from typing import Any

import numpy as np


def summarize_distances(
    distances: np.ndarray,
    percentile: float,
    threshold_floor: float,
    strategy: str = "percentile",
    sigma_k: float = 3.0,
    adaptive_factor: float = 1.0,
    min_samples_for_adaptive: int = 0,
    parameter_source: str = "config",
) -> dict[str, Any]:
    sample_count = int(distances.size)
    if distances.size == 0:
        return {
            "distance_mean": 0.0,
            "distance_std": 0.0,
            "distance_p95": 0.0,
            "distance_p99": 0.0,
            "base_threshold": 0.0,
            "final_threshold": 0.0,
            "threshold": 0.0,
            "threshold_strategy": strategy,
            "threshold_source": parameter_source,
            "threshold_percentile": float(percentile),
            "sigma_k": float(sigma_k),
            "adaptive_factor": float(adaptive_factor),
            "adaptive_applied": False,
            "min_samples_for_adaptive": int(min_samples_for_adaptive),
            "threshold_floor": float(threshold_floor),
            "num_threshold_samples": sample_count,
        }

    mean = float(np.mean(distances))
    std = float(np.std(distances))
    if strategy == "sigma":
        base_threshold = mean + float(sigma_k) * std
    elif strategy in {"percentile", "adaptive"}:
        base_threshold = float(np.percentile(distances, percentile))
    else:
        raise ValueError(f"Unsupported threshold strategy: {strategy}")

    adaptive_applied = strategy == "adaptive" and sample_count < int(min_samples_for_adaptive)
    applied_factor = float(adaptive_factor) if adaptive_applied else 1.0
    threshold = base_threshold * applied_factor
    if threshold_floor > 0.0:
        threshold = max(threshold, threshold_floor)

    return {
        "distance_mean": mean,
        "distance_std": std,
        "distance_p95": float(np.percentile(distances, 95.0)),
        "distance_p99": float(np.percentile(distances, 99.0)),
        "base_threshold": float(base_threshold),
        "final_threshold": float(threshold),
        "threshold": threshold,
        "threshold_strategy": strategy,
        "threshold_source": parameter_source,
        "threshold_percentile": float(percentile),
        "sigma_k": float(sigma_k),
        "adaptive_factor": applied_factor,
        "adaptive_applied": adaptive_applied,
        "min_samples_for_adaptive": int(min_samples_for_adaptive),
        "threshold_floor": float(threshold_floor),
        "num_threshold_samples": sample_count,
    }


def distance_to_score(distance: float, threshold: float) -> float:
    if threshold <= 0.0:
        return 0.0 if abs(distance) <= 1.0e-12 else 1.0
    return float(min(distance / threshold, 2.0) / 2.0)
