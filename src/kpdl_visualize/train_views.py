from __future__ import annotations

from collections import Counter
from typing import Any

import numpy as np

from .figures import FigureSession


def add_selected_k_figure(session: FigureSession, *, dataset: str, manifest: dict[str, Any]) -> None:
    dynamic_k = manifest.get("dynamic_k", {}) if isinstance(manifest, dict) else {}
    values = [int(value) for value in dynamic_k.get("selected_k_values", [])]
    if not values:
        session.add_warning("train: model_manifest.json has no dynamic_k.selected_k_values.")
        return
    counts = Counter(values)
    result = session.new_figure(title=f"{dataset} selected K distribution", stage="train")
    if result is None:
        return
    figure, axes = result
    keys = sorted(counts)
    axes.bar([str(key) for key in keys], [counts[key] for key in keys], color="#2f7d5b")
    axes.set_xlabel("selected K")
    axes.set_ylabel("cells")
    axes.grid(axis="y", alpha=0.25)
    figure.tight_layout()


def add_threshold_heatmap_figure(session: FigureSession, *, dataset: str, thresholds: dict[str, Any]) -> None:
    cells = thresholds.get("cells", {}) if isinstance(thresholds, dict) else {}
    values: list[tuple[int, int, float]] = []
    for cell_id, payload in cells.items():
        row, col = _parse_cell_id(str(cell_id))
        value = _to_float(payload.get("threshold")) if isinstance(payload, dict) else None
        if row is not None and col is not None and value is not None:
            values.append((row, col, value))
    if not values:
        session.add_warning("train: thresholds.json has no cell threshold values.")
        return
    rows = max(row for row, _, _ in values) + 1
    cols = max(col for _, col, _ in values) + 1
    data = np.full((rows, cols), np.nan, dtype=float)
    for row, col, value in values:
        data[row, col] = value
    result = session.new_figure(title=f"{dataset} threshold heatmap", stage="train")
    if result is None:
        return
    figure, axes = result
    image = axes.imshow(data, cmap="magma")
    axes.set_xlabel("cell col")
    axes.set_ylabel("cell row")
    figure.colorbar(image, ax=axes, label="threshold")
    figure.tight_layout()


def add_model_status_figure(session: FigureSession, *, dataset: str, manifest: dict[str, Any]) -> None:
    trained = int(manifest.get("num_models_trained", 0) or 0)
    fallback = int(manifest.get("num_fallback_cells", 0) or 0)
    result = session.new_figure(title=f"{dataset} trained vs fallback cells", stage="train")
    if result is None:
        return
    figure, axes = result
    axes.bar(["trained", "fallback"], [trained, fallback], color=["#175e8f", "#9b5a16"])
    axes.set_ylabel("cells")
    axes.grid(axis="y", alpha=0.25)
    figure.tight_layout()


def add_calibration_summary_figure(session: FigureSession, *, dataset: str, calibration: dict[str, Any]) -> None:
    metrics = ("train_core_rows_loaded", "calibration_rows_loaded", "invalid_rows")
    values = [int(calibration.get(metric, 0) or 0) for metric in metrics]
    result = session.new_figure(title=f"{dataset} calibration split summary", stage="train")
    if result is None:
        return
    figure, axes = result
    axes.bar(metrics, values, color="#24435c")
    axes.tick_params(axis="x", rotation=20)
    axes.set_ylabel("rows")
    axes.grid(axis="y", alpha=0.25)
    figure.tight_layout()


def _parse_cell_id(cell_id: str) -> tuple[int | None, int | None]:
    parts = cell_id.split("_")
    if len(parts) != 2:
        return None, None
    try:
        return int(parts[0]), int(parts[1])
    except ValueError:
        return None, None


def _to_float(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None
