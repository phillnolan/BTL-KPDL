from __future__ import annotations

from typing import Any

import numpy as np
from sklearn.metrics import precision_recall_curve, roc_curve

from .figures import FigureSession


def add_roc_pr_figure(
    session: FigureSession,
    *,
    dataset: str,
    labeled_scores: dict[str, list[float] | list[int]],
    score_column: str,
) -> None:
    labels = np.array(labeled_scores.get("labels", []), dtype=int)
    scores = np.array(labeled_scores.get("scores", []), dtype=float)
    if labels.size == 0 or scores.size == 0 or len(np.unique(labels)) < 2:
        session.add_warning(f"evaluate: not enough labeled rows for ROC/PR {score_column}.")
        return
    fpr, tpr, _ = roc_curve(labels, scores)
    precision, recall, _ = precision_recall_curve(labels, scores)
    result = session.new_figure(title=f"{dataset} ROC/PR curves ({score_column})", stage="evaluate")
    if result is None:
        return
    figure, axes = result
    axes.plot(fpr, tpr, label="ROC", linewidth=1.5)
    axes.plot(recall, precision, label="PR", linewidth=1.5)
    axes.set_xlabel("FPR / Recall")
    axes.set_ylabel("TPR / Precision")
    axes.legend()
    axes.grid(alpha=0.25)
    figure.tight_layout()


def add_confusion_matrix_figure(
    session: FigureSession,
    *,
    dataset: str,
    metrics: dict[str, Any],
    score_column: str,
) -> None:
    score_metrics = metrics.get("metrics", {}).get(score_column, {}) if isinstance(metrics, dict) else {}
    thresholds = score_metrics.get("thresholds", {})
    matrices = {name: payload for name, payload in thresholds.items() if name in {"medium", "high"}}
    if not matrices:
        session.add_warning(f"evaluate: metrics.json has no medium/high thresholds for {score_column}.")
        return
    result = session.new_figure(title=f"{dataset} medium/high confusion ({score_column})", stage="evaluate", figsize=(8.0, 3.8))
    if result is None:
        return
    figure = result[0]
    figure.clear()
    figure.suptitle(f"{dataset} medium/high confusion ({score_column})")
    axes_list = figure.subplots(1, len(matrices))
    if not isinstance(axes_list, np.ndarray):
        axes_list = np.array([axes_list])
    for axes, (name, payload) in zip(axes_list, matrices.items()):
        matrix = np.array(
            [
                [int(payload.get("tn", 0)), int(payload.get("fp", 0))],
                [int(payload.get("fn", 0)), int(payload.get("tp", 0))],
            ]
        )
        image = axes.imshow(matrix, cmap="Blues")
        axes.set_title(f"{name} >= {payload.get('threshold', '?')}")
        axes.set_xticks([0, 1])
        axes.set_xticklabels(["pred 0", "pred 1"])
        axes.set_yticks([0, 1])
        axes.set_yticklabels(["true 0", "true 1"])
        for row in range(2):
            for col in range(2):
                axes.text(col, row, str(matrix[row, col]), ha="center", va="center")
        figure.colorbar(image, ax=axes, fraction=0.046, pad=0.04)
    figure.tight_layout()


def add_score_distribution_figure(
    session: FigureSession,
    *,
    dataset: str,
    labeled_scores: dict[str, list[float] | list[int]],
    score_column: str,
) -> None:
    labels = np.array(labeled_scores.get("labels", []), dtype=int)
    scores = np.array(labeled_scores.get("scores", []), dtype=float)
    if labels.size == 0 or scores.size == 0:
        session.add_warning(f"evaluate: no labeled scores for distribution {score_column}.")
        return
    result = session.new_figure(title=f"{dataset} score distribution ({score_column})", stage="evaluate")
    if result is None:
        return
    figure, axes = result
    axes.hist(scores[labels == 0], bins=20, alpha=0.65, label="normal", color="#2f7d5b")
    axes.hist(scores[labels == 1], bins=20, alpha=0.65, label="abnormal", color="#a33a3a")
    axes.set_xlabel(score_column)
    axes.set_ylabel("frames")
    axes.legend()
    axes.grid(axis="y", alpha=0.25)
    figure.tight_layout()


def add_fp_fn_summary_figure(session: FigureSession, *, dataset: str, fp_fn_analysis: dict[str, Any]) -> None:
    counts = _extract_fp_fn_counts(fp_fn_analysis)
    if not counts:
        session.add_warning("evaluate: fp_fn_analysis has no count summary.")
        return
    labels = list(counts)
    result = session.new_figure(title=f"{dataset} FP/FN summary", stage="evaluate")
    if result is None:
        return
    figure, axes = result
    axes.bar(labels, [counts[label] for label in labels], color="#9b5a16")
    axes.tick_params(axis="x", rotation=20)
    axes.set_ylabel("frames/groups")
    axes.grid(axis="y", alpha=0.25)
    figure.tight_layout()


def add_fp_fn_summary_from_metrics(
    session: FigureSession,
    *,
    dataset: str,
    metrics: dict[str, Any],
    score_column: str,
) -> None:
    score_metrics = metrics.get("metrics", {}).get(score_column, {}) if isinstance(metrics, dict) else {}
    thresholds = score_metrics.get("thresholds", {})
    labels: list[str] = []
    values: list[int] = []
    colors: list[str] = []
    for threshold_name in ("medium", "high"):
        payload = thresholds.get(threshold_name)
        if not isinstance(payload, dict):
            continue
        labels.extend([f"{threshold_name} FP", f"{threshold_name} FN"])
        values.extend([int(payload.get("fp", 0) or 0), int(payload.get("fn", 0) or 0)])
        colors.extend(["#9b5a16", "#a33a3a"])
    if not labels:
        session.add_warning(f"evaluate: metrics.json has no FP/FN counts for {score_column}.")
        return
    result = session.new_figure(title=f"{dataset} FP/FN summary ({score_column})", stage="evaluate")
    if result is None:
        return
    figure, axes = result
    axes.bar(labels, values, color=colors)
    axes.set_ylabel("frames")
    axes.grid(axis="y", alpha=0.25)
    for index, value in enumerate(values):
        axes.text(index, value, str(value), ha="center", va="bottom")
    figure.tight_layout()


def _extract_fp_fn_counts(payload: dict[str, Any]) -> dict[str, int]:
    if "counts" in payload and isinstance(payload["counts"], dict):
        return {str(key): int(value) for key, value in payload["counts"].items()}
    counts: dict[str, int] = {}
    for key in (
        "new_false_positives",
        "persisting_false_positives",
        "new_false_negatives",
        "persisting_false_negatives",
    ):
        value = payload.get(key)
        if isinstance(value, list):
            counts[key] = len(value)
    columns = payload.get("columns")
    if isinstance(columns, list):
        for column in columns:
            if not isinstance(column, dict):
                continue
            for key, value in column.items():
                if key.endswith("_groups") and isinstance(value, list):
                    counts[key] = counts.get(key, 0) + len(value)
    return {key: value for key, value in counts.items() if value}
