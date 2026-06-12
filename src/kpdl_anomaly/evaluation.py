from __future__ import annotations

import csv
import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
from sklearn.metrics import average_precision_score, precision_recall_curve, roc_auc_score, roc_curve

from kpdl_preprocess.config import ConfigError, get_nested, resolve_path
from kpdl_preprocess.utils import ensure_dir, sorted_natural, stem_to_frame_id

from .config import AnomalyConfig
from .explanations import parse_explanation_contributions
from .io import read_json, require_files, write_json


EVALUATION_SCHEMA_VERSION = "spec_6.evaluation.v1"
EVALUATION_COMPARISON_SCHEMA_VERSION = "spec_10.evaluation_comparison.v1"
FP_FN_ANALYSIS_SCHEMA_VERSION = "spec_11.fp_fn_analysis.v1"
DEFAULT_SCORE_COLUMNS = ["frame_score", "smoothed_frame_score"]
GT_IMAGE_EXTENSIONS = {".bmp", ".png", ".jpg", ".jpeg", ".tif", ".tiff"}
LABEL_SOURCES = {"auto", "mask", "interval", "avenue_mask"}
GUARDRAIL_THRESHOLDS = {"medium", "high"}


@dataclass(frozen=True)
class FrameScoreRow:
    dataset: str
    split: str
    video_id: str
    frame_id: int
    severity: str
    top_cells: str
    explanation_contributions: list[dict[str, Any]]
    scores: dict[str, float]


@dataclass(frozen=True)
class LabelResult:
    label: int | None
    source: str
    positive_pixels: int | None = None
    mask_path: str | None = None


@dataclass
class GroundTruthState:
    test_root: Path
    intervals_by_video: dict[str, list[tuple[int, int]]]
    mask_maps_by_video: dict[str, dict[int, Path]]
    avenue_label_maps_by_video: dict[str, dict[int, LabelResult]]
    warnings: list[str]
    mask_reads: int = 0


def evaluate_results(
    config: AnomalyConfig,
    result_dir: str | Path | None = None,
    output_dir: str | Path | None = None,
    score_columns: list[str] | None = None,
    label_source: str | None = None,
) -> dict[str, Any]:
    label_source = label_source or _configured_label_source(config)
    if label_source not in LABEL_SOURCES:
        raise ConfigError(f"label_source must be one of: {', '.join(sorted(LABEL_SOURCES))}")

    result_path = Path(result_dir or config.result_dir)
    output_path = ensure_dir(output_dir or _default_evaluation_output_dir(config))
    frame_scores_path = result_path / "frame_scores.csv"
    require_files([frame_scores_path])

    requested_score_columns = score_columns or _configured_score_columns(config)
    rows, read_warnings = _read_frame_scores(frame_scores_path, requested_score_columns)
    if not rows:
        raise ConfigError(f"No frame score rows found in {frame_scores_path}")

    active_score_columns = [column for column in requested_score_columns if column in rows[0].scores]
    if not active_score_columns:
        raise ConfigError("None of the requested score columns were found in frame_scores.csv")

    gt_state = _load_ground_truth_state(config)
    labeled_rows, label_summary = _label_rows(rows, gt_state, label_source, active_score_columns)
    valid_rows = [row for row in labeled_rows if row["label"] is not None]
    if not valid_rows:
        raise ConfigError(_no_matched_ground_truth_message(config, gt_state))

    labels = [int(row["label"]) for row in valid_rows]
    metrics_by_score = {
        column: _binary_metrics(
            labels,
            [float(row[column]) for row in valid_rows],
            medium_threshold=config.alert_threshold_medium,
            high_threshold=config.alert_threshold_high,
        )
        for column in active_score_columns
    }

    summary = {
        "schema_version": EVALUATION_SCHEMA_VERSION,
        "dataset": config.dataset,
        "split": "test",
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "result_dir": str(result_path),
        "frame_scores_path": str(frame_scores_path),
        "output_dir": str(output_path),
        "score_columns": active_score_columns,
        "ground_truth": {
            "label_source": label_source,
            "test_root": str(gt_state.test_root),
            "interval_videos": len(gt_state.intervals_by_video),
            "mask_videos_loaded": len(gt_state.mask_maps_by_video),
            "avenue_mask_videos_loaded": len(gt_state.avenue_label_maps_by_video),
            "mask_reads": gt_state.mask_reads,
        },
        "frames": label_summary,
        "metrics": metrics_by_score,
        "warnings": read_warnings + gt_state.warnings + label_summary["warnings"],
    }

    _write_frame_labels(output_path / "frame_labels.csv", labeled_rows, active_score_columns)
    write_json(output_path / "metrics.json", summary)
    _write_metrics_summary(output_path / "metrics_summary.md", summary)
    return summary


def compare_evaluation_results(
    config: AnomalyConfig,
    baseline_result_dir: str | Path,
    improved_result_dir: str | Path,
    output_dir: str | Path | None = None,
    score_columns: list[str] | None = None,
    label_source: str | None = None,
    guardrail_threshold: str = "medium",
) -> dict[str, Any]:
    if guardrail_threshold not in GUARDRAIL_THRESHOLDS:
        raise ConfigError(f"guardrail_threshold must be one of: {', '.join(sorted(GUARDRAIL_THRESHOLDS))}")
    output_path = ensure_dir(Path(output_dir) if output_dir is not None else _default_evaluation_output_dir(config) / "comparison")
    baseline_path = Path(baseline_result_dir)
    improved_path = Path(improved_result_dir)
    baseline_summary = evaluate_results(
        config,
        result_dir=baseline_path,
        output_dir=output_path / "baseline",
        score_columns=score_columns,
        label_source=label_source,
    )
    improved_summary = evaluate_results(
        config,
        result_dir=improved_path,
        output_dir=output_path / "improved",
        score_columns=score_columns,
        label_source=label_source,
    )
    active_score_columns = [
        column
        for column in baseline_summary["score_columns"]
        if column in improved_summary["metrics"]
    ]
    if not active_score_columns:
        raise ConfigError("No shared score columns found between baseline and improved evaluation")

    comparisons = {
        column: _compare_score_metrics(
            baseline_summary["metrics"][column],
            improved_summary["metrics"][column],
            precision_drop_tolerance=config.evaluation.precision_drop_tolerance,
            guardrail_threshold=guardrail_threshold,
        )
        for column in active_score_columns
    }
    baseline_sources = _parameter_sources(baseline_path, config.project_root)
    improved_sources = _parameter_sources(improved_path, config.project_root)
    guardrail_pass = all(bool(comparison["guardrail"]["pass"]) for comparison in comparisons.values())
    summary = {
        "schema_version": EVALUATION_COMPARISON_SCHEMA_VERSION,
        "dataset": config.dataset,
        "split": "test",
        "compared_at": datetime.now(timezone.utc).isoformat(),
        "output_dir": str(output_path),
        "baseline": {
            "preset": config.evaluation.baseline_preset,
            "result_dir": str(baseline_path),
            "evaluation_dir": baseline_summary["output_dir"],
            "parameter_sources": baseline_sources,
            "metrics": baseline_summary["metrics"],
        },
        "improved": {
            "preset": config.evaluation.improved_preset,
            "result_dir": str(improved_path),
            "evaluation_dir": improved_summary["output_dir"],
            "parameter_sources": improved_sources,
            "metrics": improved_summary["metrics"],
        },
        "score_columns": active_score_columns,
        "guardrail": {
            "threshold": guardrail_threshold,
            "precision_drop_tolerance": config.evaluation.precision_drop_tolerance,
            "pass": guardrail_pass,
        },
        "comparisons": comparisons,
        "warnings": (
            list(baseline_summary["warnings"])
            + list(improved_summary["warnings"])
            + list(baseline_sources["warnings"])
            + list(improved_sources["warnings"])
        ),
    }
    fp_fn_analysis = _build_fp_fn_analysis(
        config,
        baseline_summary,
        improved_summary,
        comparisons,
        active_score_columns,
        guardrail_threshold,
    )
    summary["fp_fn_analysis"] = fp_fn_analysis
    write_json(output_path / "comparison.json", summary)
    write_json(output_path / "fp_fn_analysis.json", fp_fn_analysis)
    _write_fp_fn_analysis_rows(output_path / "fp_fn_analysis_rows.csv", fp_fn_analysis)
    _write_comparison_summary(output_path / "comparison_summary.md", summary)
    _write_fp_fn_analysis_summary(output_path / "fp_fn_analysis_summary.md", fp_fn_analysis)
    return summary


def _default_evaluation_output_dir(config: AnomalyConfig) -> Path:
    root = get_nested(config.raw, "evaluation", "output_root", default="outputs/evaluation")
    return resolve_path(str(root), config.project_root) / config.dataset


def _configured_score_columns(config: AnomalyConfig) -> list[str]:
    configured = get_nested(config.raw, "evaluation", "score_columns", default=None)
    if isinstance(configured, list) and all(isinstance(column, str) for column in configured):
        return configured
    return list(DEFAULT_SCORE_COLUMNS)


def _configured_label_source(config: AnomalyConfig) -> str:
    configured = str(get_nested(config.raw, "evaluation", "label_source", default="auto"))
    return configured if configured in LABEL_SOURCES else "auto"


def _read_frame_scores(
    path: Path,
    score_columns: list[str],
) -> tuple[list[FrameScoreRow], list[str]]:
    required = ["dataset", "split", "video_id", "frame_id"]
    warnings: list[str] = []
    rows: list[FrameScoreRow] = []
    with path.open("r", newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        header = list(reader.fieldnames or [])
        missing_required = [column for column in required if column not in header]
        if missing_required:
            raise ConfigError(f"{path} is missing required column(s): {', '.join(missing_required)}")

        active_score_columns = [column for column in score_columns if column in header]
        missing_score_columns = [column for column in score_columns if column not in header]
        if missing_score_columns:
            warnings.append(f"Missing score column(s) skipped: {', '.join(missing_score_columns)}")

        for index, row in enumerate(reader, start=2):
            try:
                scores = {column: float(row[column]) for column in active_score_columns}
                frame_id = int(row["frame_id"])
                explanations = parse_explanation_contributions(row.get("explanation_contributions", "[]"))
            except (TypeError, ValueError) as exc:
                raise ConfigError(f"Invalid frame score row at {path}:{index}") from exc
            rows.append(
                FrameScoreRow(
                    dataset=str(row["dataset"]),
                    split=str(row["split"]),
                    video_id=str(row["video_id"]),
                    frame_id=frame_id,
                    severity=str(row.get("severity", "")),
                    top_cells=str(row.get("top_cells", "")),
                    explanation_contributions=explanations,
                    scores=scores,
                )
            )
    return rows, warnings


def _load_ground_truth_state(config: AnomalyConfig) -> GroundTruthState:
    data = config.raw["data"]
    dataset_root = resolve_path(str(data["root"]), config.project_root)
    test_root = dataset_root / str(data["test_path"])
    if not test_root.exists():
        raise ConfigError(f"Test ground truth root does not exist: {test_root}")
    warnings: list[str] = []
    return GroundTruthState(
        test_root=test_root,
        intervals_by_video=_load_ucsd_intervals(test_root),
        mask_maps_by_video={},
        avenue_label_maps_by_video=_load_avenue_label_masks(config, dataset_root, test_root, warnings),
        warnings=warnings,
    )


def _load_ucsd_intervals(test_root: Path) -> dict[str, list[tuple[int, int]]]:
    m_files = [
        path
        for path in sorted_natural(test_root.glob("*.m"))
        if path.is_file() and not path.name.startswith("._")
    ]
    if not m_files:
        return {}

    video_dirs = [
        path
        for path in sorted_natural(test_root.iterdir())
        if path.is_dir() and not path.name.lower().endswith("_gt")
    ]
    text = m_files[0].read_text(encoding="utf-8", errors="ignore")
    interval_exprs = re.findall(r"gt_frame\s*=\s*\[([^\]]*)\]", text)
    return {
        video_dir.name: _parse_matlab_intervals(expr)
        for video_dir, expr in zip(video_dirs, interval_exprs, strict=False)
    }


def _parse_matlab_intervals(expr: str) -> list[tuple[int, int]]:
    intervals: list[tuple[int, int]] = []
    for part in expr.split(","):
        token = part.strip()
        if not token:
            continue
        if ":" in token:
            pieces = [piece.strip() for piece in token.split(":")]
            if len(pieces) != 2:
                continue
            start, end = int(pieces[0]), int(pieces[1])
        else:
            start = end = int(token)
        if start > end:
            start, end = end, start
        intervals.append((start, end))
    return intervals


def _load_avenue_label_masks(
    config: AnomalyConfig,
    dataset_root: Path,
    test_root: Path,
    warnings: list[str],
) -> dict[str, dict[int, LabelResult]]:
    label_root = _find_avenue_label_root(config, dataset_root, test_root)
    if label_root is None:
        if config.dataset.lower() == "avenue":
            warnings.append(
                "Avenue ground truth label masks were not found. Expected "
                "`testing_label_mask/*_label.mat` under the dataset root or configure "
                "`evaluation.ground_truth_path`."
            )
        return {}

    label_files = [
        path
        for path in sorted_natural(label_root.glob("*_label.mat"))
        if path.is_file() and not path.name.startswith("._")
    ]
    if not label_files:
        warnings.append(f"No Avenue label .mat files found in {label_root}")
        return {}

    try:
        import scipy.io as scipy_io
    except ImportError as exc:
        raise ConfigError("SciPy is required to read CUHK Avenue ground-truth .mat files") from exc

    label_maps: dict[str, dict[int, LabelResult]] = {}
    for path in label_files:
        video_id = _avenue_video_id_from_label_path(path)
        if video_id is None:
            warnings.append(f"Skipped unrecognized Avenue label file name: {path}")
            continue
        try:
            mat = scipy_io.loadmat(path, squeeze_me=False, struct_as_record=False)
        except Exception as exc:  # pragma: no cover - defensive around scipy parsers.
            warnings.append(f"Could not read Avenue label file {path}: {exc}")
            continue
        if "volLabel" not in mat:
            warnings.append(f"Avenue label file is missing `volLabel`: {path}")
            continue
        label_maps[video_id] = _avenue_frame_label_map(mat["volLabel"], path)
    return label_maps


def _find_avenue_label_root(config: AnomalyConfig, dataset_root: Path, test_root: Path) -> Path | None:
    configured = get_nested(config.raw, "evaluation", "ground_truth_path", default=None)
    roots: list[Path] = []
    if configured:
        roots.append(resolve_path(str(configured), config.project_root))
    roots.extend(
        [
            dataset_root,
            test_root,
            test_root.parent,
            dataset_root / "ground_truth_demo",
            dataset_root / "ground_truth_demo" / "ground_truth_demo",
        ]
    )

    candidates: list[Path] = []
    for root in roots:
        candidates.append(root if root.name == "testing_label_mask" else root / "testing_label_mask")
    for candidate in candidates:
        if candidate.exists() and candidate.is_dir():
            return candidate
    return None


def _avenue_video_id_from_label_path(path: Path) -> str | None:
    match = re.match(r"(\d+)_label$", path.stem, flags=re.IGNORECASE)
    if not match:
        return None
    return match.group(1).zfill(2)


def _avenue_frame_label_map(vol_label: Any, mat_path: Path) -> dict[int, LabelResult]:
    label_map: dict[int, LabelResult] = {}
    array = np.asarray(vol_label)
    if array.dtype == object:
        frame_masks = array.ravel()
        for frame_id, frame_mask in enumerate(frame_masks, start=1):
            positive_pixels = int(np.count_nonzero(frame_mask))
            label_map[frame_id] = LabelResult(
                label=1 if positive_pixels > 0 else 0,
                source="avenue_mask",
                positive_pixels=positive_pixels,
                mask_path=str(mat_path),
            )
        return label_map

    frame_masks = _numeric_label_frames(array)
    for frame_id, frame_mask in enumerate(frame_masks, start=1):
        positive_pixels = int(np.count_nonzero(frame_mask))
        label_map[frame_id] = LabelResult(
            label=1 if positive_pixels > 0 else 0,
            source="avenue_mask",
            positive_pixels=positive_pixels,
            mask_path=str(mat_path),
        )
    return label_map


def _numeric_label_frames(array: np.ndarray) -> np.ndarray:
    if array.ndim == 1:
        return array
    if array.ndim == 2 and 1 in array.shape:
        return array.reshape(-1)
    if array.ndim >= 3:
        frame_axis = int(np.argmax(array.shape))
        return np.moveaxis(array, frame_axis, 0)
    return array.reshape(-1)


def _label_rows(
    rows: list[FrameScoreRow],
    gt_state: GroundTruthState,
    label_source: str,
    score_columns: list[str],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    labeled_rows: list[dict[str, Any]] = []
    source_counts = {"mask": 0, "interval": 0, "missing": 0}
    warnings: list[str] = []
    missing_examples: list[str] = []

    for row in rows:
        label = _label_for_frame(gt_state, row.video_id, row.frame_id, label_source)
        source_counts[label.source] = source_counts.get(label.source, 0) + 1
        if label.label is None and len(missing_examples) < 10:
            missing_examples.append(f"{row.video_id}:{row.frame_id}")
        output_row: dict[str, Any] = {
            "dataset": row.dataset,
            "split": row.split,
            "video_id": row.video_id,
            "frame_id": row.frame_id,
            "label": label.label,
            "label_source": label.source,
            "positive_pixels": label.positive_pixels,
            "mask_path": label.mask_path,
            "severity": row.severity,
            "top_cells": row.top_cells,
            "explanation_contributions": json.dumps(row.explanation_contributions, ensure_ascii=False),
        }
        for column in score_columns:
            output_row[column] = row.scores[column]
        labeled_rows.append(output_row)

    valid_labels = [int(row["label"]) for row in labeled_rows if row["label"] is not None]
    if missing_examples:
        warnings.append("Unlabeled scored frame examples: " + ", ".join(missing_examples))

    return labeled_rows, {
        "scored_frames": len(rows),
        "labeled_frames": len(valid_labels),
        "unlabeled_frames": len(rows) - len(valid_labels),
        "positive_frames": int(sum(valid_labels)),
        "negative_frames": int(len(valid_labels) - sum(valid_labels)),
        "label_source_counts": source_counts,
        "warnings": warnings,
    }


def _label_for_frame(
    gt_state: GroundTruthState,
    video_id: str,
    frame_id: int,
    label_source: str,
) -> LabelResult:
    if label_source in {"auto", "avenue_mask"}:
        avenue_label = _label_from_avenue_mask(gt_state, video_id, frame_id)
        if avenue_label is not None:
            return avenue_label
        if label_source == "avenue_mask":
            return LabelResult(label=None, source="missing")

    if label_source in {"auto", "mask"}:
        mask_label = _label_from_mask(gt_state, video_id, frame_id)
        if mask_label is not None:
            return mask_label
        if label_source == "mask":
            return LabelResult(label=None, source="missing")

    if label_source in {"auto", "interval"}:
        intervals = gt_state.intervals_by_video.get(video_id)
        if intervals is not None:
            is_positive = any(start <= frame_id <= end for start, end in intervals)
            return LabelResult(label=1 if is_positive else 0, source="interval")
    return LabelResult(label=None, source="missing")


def _label_from_avenue_mask(
    gt_state: GroundTruthState,
    video_id: str,
    frame_id: int,
) -> LabelResult | None:
    for key in _video_id_lookup_keys(video_id):
        label_map = gt_state.avenue_label_maps_by_video.get(key)
        if label_map is not None:
            return label_map.get(frame_id)
    return None


def _video_id_lookup_keys(video_id: str) -> list[str]:
    keys = [video_id]
    if video_id.isdigit():
        stripped = str(int(video_id))
        padded = video_id.zfill(2)
        for key in (stripped, padded):
            if key not in keys:
                keys.append(key)
    return keys


def _label_from_mask(
    gt_state: GroundTruthState,
    video_id: str,
    frame_id: int,
) -> LabelResult | None:
    mask_map = _mask_map_for_video(gt_state, video_id)
    mask_path = mask_map.get(frame_id)
    if mask_path is None:
        return None

    try:
        import cv2
    except ImportError as exc:
        raise ConfigError("OpenCV is required to read ground-truth mask images") from exc

    mask = cv2.imread(str(mask_path), cv2.IMREAD_GRAYSCALE)
    if mask is None:
        gt_state.warnings.append(f"Could not read ground-truth mask: {mask_path}")
        return None
    gt_state.mask_reads += 1
    positive_pixels = int(np.count_nonzero(mask))
    return LabelResult(
        label=1 if positive_pixels > 0 else 0,
        source="mask",
        positive_pixels=positive_pixels,
        mask_path=str(mask_path),
    )


def _mask_map_for_video(gt_state: GroundTruthState, video_id: str) -> dict[int, Path]:
    if video_id in gt_state.mask_maps_by_video:
        return gt_state.mask_maps_by_video[video_id]

    gt_dir = gt_state.test_root / f"{video_id}_gt"
    if not gt_dir.exists():
        gt_state.mask_maps_by_video[video_id] = {}
        return {}

    mask_map: dict[int, Path] = {}
    files = [
        path
        for path in sorted_natural(gt_dir.iterdir())
        if path.is_file() and path.suffix.lower() in GT_IMAGE_EXTENSIONS
    ]
    for index, path in enumerate(files, start=1):
        mask_map[stem_to_frame_id(path, index)] = path
    gt_state.mask_maps_by_video[video_id] = mask_map
    return mask_map


def _no_matched_ground_truth_message(config: AnomalyConfig, gt_state: GroundTruthState) -> str:
    message = "No scored frames could be matched to ground truth labels"
    if config.dataset.lower() != "avenue" or gt_state.avenue_label_maps_by_video:
        return message
    return (
        f"{message}. Avenue evaluation requires official `testing_label_mask/*_label.mat` "
        "ground-truth files. Download the CUHK Avenue Ground truth package and place "
        "`testing_label_mask` under the Avenue dataset root, or set "
        "`evaluation.ground_truth_path` to that directory."
    )


def _binary_metrics(
    labels: list[int],
    scores: list[float],
    medium_threshold: float,
    high_threshold: float,
) -> dict[str, Any]:
    y_true = np.asarray(labels, dtype=np.int32)
    y_score = np.asarray(scores, dtype=np.float64)
    positives = int(np.sum(y_true == 1))
    negatives = int(np.sum(y_true == 0))
    payload: dict[str, Any] = {
        "num_frames": int(len(y_true)),
        "positive_frames": positives,
        "negative_frames": negatives,
        "score_min": float(np.min(y_score)),
        "score_mean": float(np.mean(y_score)),
        "score_max": float(np.max(y_score)),
        "roc_auc": None,
        "pr_auc": None,
        "average_precision": None,
        "eer": None,
        "eer_threshold": None,
        "best_f1": None,
        "best_f1_threshold": None,
        "youden_j": None,
        "youden_threshold": None,
        "thresholds": {
            "medium": _threshold_metrics(y_true, y_score, medium_threshold),
            "high": _threshold_metrics(y_true, y_score, high_threshold),
        },
        "warnings": [],
    }
    if positives == 0 or negatives == 0:
        payload["warnings"].append("ROC-AUC/EER require both positive and negative frames")
        return payload

    payload["roc_auc"] = float(roc_auc_score(y_true, y_score))
    payload["pr_auc"] = float(average_precision_score(y_true, y_score))
    payload["average_precision"] = payload["pr_auc"]

    fpr, tpr, roc_thresholds = roc_curve(y_true, y_score)
    fnr = 1.0 - tpr
    eer_index = int(np.argmin(np.abs(fpr - fnr)))
    payload["eer"] = float((fpr[eer_index] + fnr[eer_index]) / 2.0)
    payload["eer_threshold"] = _finite_threshold(float(roc_thresholds[eer_index]), y_score)

    youden_values = tpr - fpr
    youden_index = int(np.argmax(youden_values))
    payload["youden_j"] = float(youden_values[youden_index])
    payload["youden_threshold"] = _finite_threshold(float(roc_thresholds[youden_index]), y_score)

    precision, recall, pr_thresholds = precision_recall_curve(y_true, y_score)
    f1 = np.divide(
        2.0 * precision * recall,
        precision + recall,
        out=np.zeros_like(precision, dtype=np.float64),
        where=(precision + recall) > 0.0,
    )
    f1_index = int(np.argmax(f1))
    payload["best_f1"] = float(f1[f1_index])
    if f1_index < len(pr_thresholds):
        payload["best_f1_threshold"] = float(pr_thresholds[f1_index])
    else:
        payload["best_f1_threshold"] = float(np.min(y_score) - 1.0e-12)
    return payload


def _threshold_metrics(y_true: np.ndarray, y_score: np.ndarray, threshold: float) -> dict[str, Any]:
    y_pred = y_score >= threshold
    positives = y_true == 1
    negatives = y_true == 0
    tp = int(np.sum(y_pred & positives))
    fp = int(np.sum(y_pred & negatives))
    tn = int(np.sum(~y_pred & negatives))
    fn = int(np.sum(~y_pred & positives))
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = _f1(precision, recall)
    fpr = fp / (fp + tn) if fp + tn else 0.0
    fnr = fn / (fn + tp) if fn + tp else 0.0
    return {
        "threshold": float(threshold),
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "precision": float(precision),
        "recall": float(recall),
        "f1": float(f1),
        "fpr": float(fpr),
        "fnr": float(fnr),
    }


def _compare_score_metrics(
    baseline: dict[str, Any],
    improved: dict[str, Any],
    precision_drop_tolerance: float,
    guardrail_threshold: str,
) -> dict[str, Any]:
    baseline_threshold = dict(baseline.get("thresholds", {}).get(guardrail_threshold, {}))
    improved_threshold = dict(improved.get("thresholds", {}).get(guardrail_threshold, {}))
    baseline_precision = float(baseline_threshold.get("precision", 0.0))
    improved_precision = float(improved_threshold.get("precision", 0.0))
    baseline_recall = float(baseline_threshold.get("recall", 0.0))
    improved_recall = float(improved_threshold.get("recall", 0.0))
    baseline_ranking = _ranking_metrics(baseline)
    improved_ranking = _ranking_metrics(improved)
    precision_required = baseline_precision * (1.0 - float(precision_drop_tolerance))
    recall_pass = improved_recall >= baseline_recall
    precision_pass = improved_precision >= precision_required
    return {
        "threshold_metrics": {
            "baseline": baseline_threshold,
            "improved": improved_threshold,
            "delta": {
                "precision": improved_precision - baseline_precision,
                "recall": improved_recall - baseline_recall,
                "f1": float(improved_threshold.get("f1", 0.0)) - float(baseline_threshold.get("f1", 0.0)),
            },
        },
        "ranking_metrics": {
            "baseline": baseline_ranking,
            "improved": improved_ranking,
            "delta": {
                key: _optional_delta(
                    baseline_ranking.get(key),
                    improved_ranking.get(key),
                )
                for key in ("roc_auc", "average_precision", "best_f1")
            },
        },
        "guardrail": {
            "threshold": guardrail_threshold,
            "recall_baseline": baseline_recall,
            "recall_improved": improved_recall,
            "recall_pass": recall_pass,
            "precision_baseline": baseline_precision,
            "precision_improved": improved_precision,
            "precision_required": precision_required,
            "precision_drop_tolerance": float(precision_drop_tolerance),
            "precision_pass": precision_pass,
            "pass": recall_pass and precision_pass,
        },
    }


def _build_fp_fn_analysis(
    config: AnomalyConfig,
    baseline_summary: dict[str, Any],
    improved_summary: dict[str, Any],
    comparisons: dict[str, Any],
    score_columns: list[str],
    guardrail_threshold: str,
) -> dict[str, Any]:
    baseline_rows = _read_labeled_frame_rows(Path(baseline_summary["output_dir"]) / "frame_labels.csv", score_columns)
    improved_rows = _read_labeled_frame_rows(Path(improved_summary["output_dir"]) / "frame_labels.csv", score_columns)
    baseline_by_key = {_frame_row_key(row): row for row in baseline_rows if row["label"] is not None}
    improved_by_key = {_frame_row_key(row): row for row in improved_rows if row["label"] is not None}
    shared_keys = sorted(set(baseline_by_key) & set(improved_by_key))
    missing_baseline = sorted(set(improved_by_key) - set(baseline_by_key))
    missing_improved = sorted(set(baseline_by_key) - set(improved_by_key))

    columns: dict[str, Any] = {}
    overall_status = "pass"
    for column in score_columns:
        comparison = comparisons[column]
        threshold = float(comparison["threshold_metrics"]["baseline"].get("threshold", _score_threshold(config, guardrail_threshold)))
        guardrail = comparison["guardrail"]
        precision_drop = _precision_drop_status(
            baseline_precision=float(guardrail.get("precision_baseline", 0.0)),
            improved_precision=float(guardrail.get("precision_improved", 0.0)),
            analysis_threshold=config.evaluation.fp_analysis_drop_threshold,
            fail_threshold=config.evaluation.precision_drop_tolerance,
        )
        categories: dict[str, list[dict[str, Any]]] = {
            "new_false_positives": [],
            "resolved_false_positives": [],
            "persisting_false_positives": [],
            "new_false_negatives": [],
            "resolved_false_negatives": [],
            "persisting_false_negatives": [],
        }

        for key in shared_keys:
            baseline_row = baseline_by_key[key]
            improved_row = improved_by_key[key]
            if column not in baseline_row["scores"] or column not in improved_row["scores"]:
                continue
            baseline_state = _prediction_state(
                int(baseline_row["label"]),
                float(baseline_row["scores"][column]),
                threshold,
            )
            improved_state = _prediction_state(
                int(improved_row["label"]),
                float(improved_row["scores"][column]),
                threshold,
            )
            if improved_state == "fp" and baseline_state != "fp":
                categories["new_false_positives"].append(
                    _fp_fn_record("new_false_positive", column, baseline_row, improved_row, baseline_state, improved_state, threshold)
                )
            elif improved_state == "fp" and baseline_state == "fp":
                categories["persisting_false_positives"].append(
                    _fp_fn_record("persisting_false_positive", column, baseline_row, improved_row, baseline_state, improved_state, threshold)
                )
            elif baseline_state == "fp" and improved_state != "fp":
                categories["resolved_false_positives"].append(
                    _fp_fn_record("resolved_false_positive", column, baseline_row, improved_row, baseline_state, improved_state, threshold)
                )

            if improved_state == "fn" and baseline_state != "fn":
                categories["new_false_negatives"].append(
                    _fp_fn_record("new_false_negative", column, baseline_row, improved_row, baseline_state, improved_state, threshold)
                )
            elif improved_state == "fn" and baseline_state == "fn":
                categories["persisting_false_negatives"].append(
                    _fp_fn_record("persisting_false_negative", column, baseline_row, improved_row, baseline_state, improved_state, threshold)
                )
            elif baseline_state == "fn" and improved_state != "fn":
                categories["resolved_false_negatives"].append(
                    _fp_fn_record("resolved_false_negative", column, baseline_row, improved_row, baseline_state, improved_state, threshold)
                )

        counts = {name: len(records) for name, records in categories.items()}
        columns[column] = {
            "threshold": threshold,
            "precision_drop": precision_drop,
            "tradeoff": _tradeoff_summary(comparison),
            "counts": counts,
            **categories,
            "new_false_positive_groups": _group_fp_fn_records(categories["new_false_positives"]),
            "new_false_negative_groups": _group_fp_fn_records(categories["new_false_negatives"]),
            "resolved_false_negative_groups": _group_fp_fn_records(categories["resolved_false_negatives"]),
        }
        overall_status = _worse_analysis_status(overall_status, precision_drop["status"])

    return {
        "schema_version": FP_FN_ANALYSIS_SCHEMA_VERSION,
        "dataset": config.dataset,
        "guardrail_threshold": guardrail_threshold,
        "fp_analysis_drop_threshold": float(config.evaluation.fp_analysis_drop_threshold),
        "precision_drop_tolerance": float(config.evaluation.precision_drop_tolerance),
        "overall": {
            "status": overall_status,
            "pass": overall_status != "fail",
            "fp_analysis_required": any(
                bool(column["precision_drop"]["fp_analysis_required"])
                for column in columns.values()
            ),
        },
        "score_columns": columns,
        "frames": {
            "baseline_labeled": len(baseline_by_key),
            "improved_labeled": len(improved_by_key),
            "shared_labeled": len(shared_keys),
            "missing_in_baseline": len(missing_baseline),
            "missing_in_improved": len(missing_improved),
        },
        "warnings": _fp_fn_analysis_warnings(missing_baseline, missing_improved),
    }


def _read_labeled_frame_rows(path: Path, score_columns: list[str]) -> list[dict[str, Any]]:
    require_files([path])
    rows: list[dict[str, Any]] = []
    with path.open("r", newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        header = list(reader.fieldnames or [])
        required = ["dataset", "split", "video_id", "frame_id", "label"]
        missing = [column for column in required if column not in header]
        if missing:
            raise ConfigError(f"{path} is missing required column(s): {', '.join(missing)}")

        active_score_columns = [column for column in score_columns if column in header]
        for index, row in enumerate(reader, start=2):
            try:
                label = None if row.get("label") in {None, ""} else int(row["label"])
                frame_id = int(row["frame_id"])
                scores = {column: float(row[column]) for column in active_score_columns}
                explanations = parse_explanation_contributions(row.get("explanation_contributions", "[]"))
            except (TypeError, ValueError, json.JSONDecodeError) as exc:
                raise ConfigError(f"Invalid labeled frame row at {path}:{index}") from exc
            rows.append(
                {
                    "dataset": str(row["dataset"]),
                    "split": str(row["split"]),
                    "video_id": str(row["video_id"]),
                    "frame_id": frame_id,
                    "label": label,
                    "severity": str(row.get("severity", "")),
                    "top_cells": _parse_top_cells(row.get("top_cells", "[]")),
                    "explanation_contributions": explanations,
                    "scores": scores,
                }
            )
    return rows


def _frame_row_key(row: dict[str, Any]) -> tuple[str, str, str, int]:
    return (
        str(row["dataset"]),
        str(row["split"]),
        str(row["video_id"]),
        int(row["frame_id"]),
    )


def _score_threshold(config: AnomalyConfig, guardrail_threshold: str) -> float:
    if guardrail_threshold == "high":
        return float(config.alert_threshold_high)
    return float(config.alert_threshold_medium)


def _prediction_state(label: int, score: float, threshold: float) -> str:
    predicted_positive = score >= threshold
    if label == 1 and predicted_positive:
        return "tp"
    if label == 0 and predicted_positive:
        return "fp"
    if label == 0 and not predicted_positive:
        return "tn"
    return "fn"


def _precision_drop_status(
    baseline_precision: float,
    improved_precision: float,
    analysis_threshold: float,
    fail_threshold: float,
) -> dict[str, Any]:
    absolute_delta = improved_precision - baseline_precision
    if baseline_precision > 0.0:
        relative_drop = max(0.0, (baseline_precision - improved_precision) / baseline_precision)
    else:
        relative_drop = 0.0

    if relative_drop > fail_threshold:
        status = "fail"
    elif relative_drop >= analysis_threshold:
        status = "warning"
    else:
        status = "pass"
    return {
        "status": status,
        "pass": status != "fail",
        "fp_analysis_required": status in {"warning", "fail"},
        "baseline_precision": float(baseline_precision),
        "improved_precision": float(improved_precision),
        "absolute_delta": float(absolute_delta),
        "relative_drop": float(relative_drop),
        "relative_drop_percent": float(relative_drop * 100.0),
        "analysis_threshold": float(analysis_threshold),
        "fail_threshold": float(fail_threshold),
    }


def _fp_fn_record(
    error_type: str,
    score_column: str,
    baseline_row: dict[str, Any],
    improved_row: dict[str, Any],
    baseline_state: str,
    improved_state: str,
    threshold: float,
) -> dict[str, Any]:
    focus_row = baseline_row if error_type.startswith("resolved_") else improved_row
    explanation = _explanation_summary(
        focus_row["explanation_contributions"],
        top_cells=focus_row["top_cells"],
    )
    baseline_score = float(baseline_row["scores"][score_column])
    improved_score = float(improved_row["scores"][score_column])
    return {
        "error_type": error_type,
        "score_column": score_column,
        "dataset": str(improved_row["dataset"]),
        "split": str(improved_row["split"]),
        "video_id": str(improved_row["video_id"]),
        "frame_id": int(improved_row["frame_id"]),
        "label": int(improved_row["label"]),
        "baseline_score": baseline_score,
        "improved_score": improved_score,
        "score_delta": float(improved_score - baseline_score),
        "threshold": float(threshold),
        "baseline_state": baseline_state,
        "improved_state": improved_state,
        "severity": str(focus_row.get("severity", "")),
        **explanation,
    }


def _explanation_summary(
    explanations: list[dict[str, Any]],
    top_cells: list[str],
) -> dict[str, Any]:
    cell_ids = _unique_strings(top_cells)
    component_ids: list[str] = []
    rule_ids: list[str] = []
    contribution_types: list[str] = []
    for contribution in explanations:
        cell_ids.extend(_contribution_cell_ids(contribution))
        component_ids.append(str(contribution.get("component_id") or ""))
        rule_ids.append(str(contribution.get("rule_id") or ""))
        contribution_types.append(str(contribution.get("contribution_type") or ""))

    top = _top_explanation(explanations)
    unique_cell_ids = _unique_strings(cell_ids)
    unique_component_ids = _unique_strings(component_ids)
    unique_rule_ids = _unique_strings(rule_ids)
    return {
        "top_cells": _unique_strings(top_cells),
        "cell_ids": unique_cell_ids,
        "component_ids": unique_component_ids,
        "rule_ids": unique_rule_ids,
        "contribution_types": _unique_strings(contribution_types),
        "top_cell_id": (_first_non_empty(_contribution_cell_ids(top)) if top else "") or _first_non_empty(unique_cell_ids),
        "top_component_id": (str(top.get("component_id") or "") if top else "") or _first_non_empty(unique_component_ids),
        "top_rule_id": (str(top.get("rule_id") or "") if top else "") or _first_non_empty(unique_rule_ids),
        "top_contribution_type": str(top.get("contribution_type") or "") if top else "",
        "top_contribution_score": float(top.get("contribution_score", 0.0)) if top else 0.0,
        "top_reason": str(top.get("reason") or "") if top else "",
    }


def _parse_top_cells(value: str | None) -> list[str]:
    if value is None or value == "":
        return []
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError:
        return _unique_strings(part.strip() for part in value.split(","))
    if not isinstance(parsed, list):
        return []
    return _unique_strings(str(item) for item in parsed)


def _contribution_cell_ids(contribution: dict[str, Any]) -> list[str]:
    values = [str(contribution.get("cell_id") or "")]
    component_cells = contribution.get("component_cells", [])
    if isinstance(component_cells, list):
        values.extend(str(cell) for cell in component_cells)
    return _unique_strings(values)


def _top_explanation(explanations: list[dict[str, Any]]) -> dict[str, Any] | None:
    if not explanations:
        return None

    def sort_key(indexed: tuple[int, dict[str, Any]]) -> tuple[int, float, int]:
        index, contribution = indexed
        rank = contribution.get("explanation_rank")
        rank_value = int(rank) if isinstance(rank, int) and rank > 0 else index + 1
        return (rank_value, -float(contribution.get("contribution_score", 0.0)), index)

    return min(enumerate(explanations), key=sort_key)[1]


def _unique_strings(values: Any) -> list[str]:
    unique: list[str] = []
    for value in values:
        text = str(value).strip()
        if text and text.lower() != "none" and text not in unique:
            unique.append(text)
    return unique


def _first_non_empty(values: list[str]) -> str:
    return values[0] if values else ""


def _tradeoff_summary(comparison: dict[str, Any]) -> dict[str, Any]:
    threshold_delta = comparison["threshold_metrics"]["delta"]
    ranking_delta = comparison["ranking_metrics"]["delta"]
    return {
        "precision_delta": threshold_delta.get("precision"),
        "recall_delta": threshold_delta.get("recall"),
        "f1_delta": threshold_delta.get("f1"),
        "roc_auc_delta": ranking_delta.get("roc_auc"),
        "average_precision_delta": ranking_delta.get("average_precision"),
        "best_f1_delta": ranking_delta.get("best_f1"),
    }


def _group_fp_fn_records(records: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    return {
        "by_video": _count_record_values(records, "video_id"),
        "by_cell": _count_record_list_values(records, "cell_ids"),
        "by_component": _count_record_list_values(records, "component_ids"),
        "by_rule": _count_record_list_values(records, "rule_ids"),
        "by_contribution_type": _count_record_list_values(records, "contribution_types"),
    }


def _count_record_values(records: list[dict[str, Any]], field: str) -> list[dict[str, Any]]:
    counts: dict[str, int] = {}
    for record in records:
        value = str(record.get(field) or "")
        if value:
            counts[value] = counts.get(value, 0) + 1
    return _sorted_counts(counts)


def _count_record_list_values(records: list[dict[str, Any]], field: str) -> list[dict[str, Any]]:
    counts: dict[str, int] = {}
    for record in records:
        for value in record.get(field, []):
            text = str(value)
            if text:
                counts[text] = counts.get(text, 0) + 1
    return _sorted_counts(counts)


def _sorted_counts(counts: dict[str, int]) -> list[dict[str, Any]]:
    return [
        {"value": value, "count": count}
        for value, count in sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    ]


def _worse_analysis_status(current: str, candidate: str) -> str:
    order = {"pass": 0, "warning": 1, "fail": 2}
    return candidate if order[candidate] > order[current] else current


def _fp_fn_analysis_warnings(
    missing_baseline: list[tuple[str, str, str, int]],
    missing_improved: list[tuple[str, str, str, int]],
) -> list[str]:
    warnings: list[str] = []
    if missing_baseline:
        warnings.append(f"{len(missing_baseline)} labeled frame(s) exist only in improved evaluation")
    if missing_improved:
        warnings.append(f"{len(missing_improved)} labeled frame(s) exist only in baseline evaluation")
    return warnings


def _ranking_metrics(metrics: dict[str, Any]) -> dict[str, Any]:
    average_precision = metrics.get("average_precision", metrics.get("pr_auc"))
    return {
        "roc_auc": metrics.get("roc_auc"),
        "average_precision": average_precision,
        "pr_auc": metrics.get("pr_auc"),
        "best_f1": metrics.get("best_f1"),
        "best_f1_threshold": metrics.get("best_f1_threshold"),
    }


def _optional_delta(baseline: Any, improved: Any) -> float | None:
    if baseline is None or improved is None:
        return None
    return float(improved) - float(baseline)


def _f1(precision: float, recall: float) -> float:
    denominator = precision + recall
    if denominator <= 0.0:
        return 0.0
    return float(2.0 * precision * recall / denominator)


def _parameter_sources(result_path: Path, project_root: Path) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "result_dir": str(result_path),
        "scoring_stats_path": None,
        "model_dir": None,
        "model_manifest_path": None,
        "threshold_source": "unknown",
        "configured_no_validation_mode": None,
        "effective_no_validation_mode": None,
        "calibration_split": {},
        "dynamic_k": {},
        "warnings": [],
    }
    stats_path = result_path / "scoring_stats.json"
    if not stats_path.exists():
        payload["warnings"].append(f"missing scoring stats: {stats_path}")
        return payload

    payload["scoring_stats_path"] = str(stats_path)
    stats = read_json(stats_path)
    model_dir_value = stats.get("model_dir")
    if not model_dir_value:
        payload["warnings"].append("scoring_stats.json does not contain model_dir")
        return payload

    model_dir = resolve_path(str(model_dir_value), project_root)
    payload["model_dir"] = str(model_dir)
    manifest_path = model_dir / "model_manifest.json"
    if not manifest_path.exists():
        payload["warnings"].append(f"missing model manifest: {manifest_path}")
        return payload

    payload["model_manifest_path"] = str(manifest_path)
    manifest = read_json(manifest_path)
    payload.update(
        {
            "threshold_source": str(manifest.get("threshold_source", "unknown")),
            "configured_no_validation_mode": manifest.get("configured_no_validation_mode"),
            "effective_no_validation_mode": manifest.get("effective_no_validation_mode"),
            "calibration_split": dict(manifest.get("calibration_split", {})),
            "dynamic_k": dict(manifest.get("dynamic_k", {})),
        }
    )
    return payload


def _finite_threshold(threshold: float, scores: np.ndarray) -> float:
    if np.isfinite(threshold):
        return float(threshold)
    return float(np.max(scores) + 1.0e-12)


def _write_frame_labels(path: Path, rows: list[dict[str, Any]], score_columns: list[str]) -> None:
    columns = [
        "dataset",
        "split",
        "video_id",
        "frame_id",
        "label",
        "label_source",
        "positive_pixels",
        "mask_path",
        "severity",
        "top_cells",
        "explanation_contributions",
    ] + score_columns
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def _write_metrics_summary(path: Path, summary: dict[str, Any]) -> None:
    lines = [
        f"# SPEC 6 Evaluation - {summary['dataset']}",
        "",
        f"- Result dir: `{summary['result_dir']}`",
        f"- Ground truth: `{summary['ground_truth']['label_source']}` from `{summary['ground_truth']['test_root']}`",
        f"- Labeled frames: {summary['frames']['labeled_frames']} / {summary['frames']['scored_frames']}",
        f"- Positive frames: {summary['frames']['positive_frames']}",
        f"- Negative frames: {summary['frames']['negative_frames']}",
        "",
        "| score | ROC-AUC | PR-AUC | EER | Best F1 | EER threshold |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for column, metrics in summary["metrics"].items():
        lines.append(
            "| "
            + " | ".join(
                [
                    column,
                    _md_float(metrics["roc_auc"]),
                    _md_float(metrics["pr_auc"]),
                    _md_float(metrics["eer"]),
                    _md_float(metrics["best_f1"]),
                    _md_float(metrics["eer_threshold"]),
                ]
            )
            + " |"
        )
    if summary["warnings"]:
        lines.extend(["", "## Warnings", ""])
        lines.extend(f"- {warning}" for warning in summary["warnings"])
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _write_comparison_summary(path: Path, summary: dict[str, Any]) -> None:
    guardrail = summary["guardrail"]
    lines = [
        f"# SPEC 10 Evaluation Comparison - {summary['dataset']}",
        "",
        f"- Baseline result: `{summary['baseline']['result_dir']}`",
        f"- Improved result: `{summary['improved']['result_dir']}`",
        f"- Guardrail threshold: `{guardrail['threshold']}`",
        f"- Precision drop tolerance: `{guardrail['precision_drop_tolerance']}`",
        f"- Overall guardrail: `{'pass' if guardrail['pass'] else 'fail'}`",
        "",
        "## Parameter Sources",
        "",
        "| run | threshold source | no_validation_mode | calibration split | calibration rows |",
        "| --- | --- | --- | --- | ---: |",
    ]
    for run_key in ("baseline", "improved"):
        source = summary[run_key]["parameter_sources"]
        calibration = dict(source.get("calibration_split", {}))
        lines.append(
            "| "
            + " | ".join(
                [
                    run_key,
                    str(source.get("threshold_source", "unknown")),
                    str(source.get("effective_no_validation_mode")),
                    str(calibration.get("split_method", "unknown")),
                    str(calibration.get("calibration_rows_loaded", 0)),
                ]
            )
            + " |"
        )
    lines.extend(
        [
            "",
            "## Metrics",
            "",
            "| score | guardrail | recall baseline | recall improved | precision baseline | precision improved | precision required | F1 delta | ROC-AUC delta | Average Precision delta |",
            "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for score, comparison in summary["comparisons"].items():
        metric_delta = comparison["threshold_metrics"]["delta"]
        ranking_delta = comparison["ranking_metrics"]["delta"]
        row_guardrail = comparison["guardrail"]
        lines.append(
            "| "
            + " | ".join(
                [
                    score,
                    "pass" if row_guardrail["pass"] else "fail",
                    _md_float(row_guardrail["recall_baseline"]),
                    _md_float(row_guardrail["recall_improved"]),
                    _md_float(row_guardrail["precision_baseline"]),
                    _md_float(row_guardrail["precision_improved"]),
                    _md_float(row_guardrail["precision_required"]),
                    _md_float(metric_delta["f1"]),
                    _md_float(ranking_delta["roc_auc"]),
                    _md_float(ranking_delta["average_precision"]),
                ]
            )
            + " |"
        )
    if summary["warnings"]:
        lines.extend(["", "## Warnings", ""])
        lines.extend(f"- {warning}" for warning in summary["warnings"])
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _write_fp_fn_analysis_rows(path: Path, analysis: dict[str, Any]) -> None:
    fieldnames = [
        "score_column",
        "error_type",
        "dataset",
        "split",
        "video_id",
        "frame_id",
        "label",
        "baseline_score",
        "improved_score",
        "score_delta",
        "threshold",
        "baseline_state",
        "improved_state",
        "severity",
        "top_cells",
        "cell_ids",
        "component_ids",
        "rule_ids",
        "contribution_types",
        "top_cell_id",
        "top_component_id",
        "top_rule_id",
        "top_contribution_type",
        "top_contribution_score",
        "top_reason",
    ]
    categories = [
        "new_false_positives",
        "resolved_false_positives",
        "persisting_false_positives",
        "new_false_negatives",
        "resolved_false_negatives",
        "persisting_false_negatives",
    ]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for column in analysis["score_columns"].values():
            for category in categories:
                for record in column[category]:
                    row = dict(record)
                    for list_field in ("top_cells", "cell_ids", "component_ids", "rule_ids", "contribution_types"):
                        row[list_field] = json.dumps(row.get(list_field, []), ensure_ascii=False)
                    writer.writerow({field: row.get(field, "") for field in fieldnames})


def _write_fp_fn_analysis_summary(path: Path, analysis: dict[str, Any]) -> None:
    overall = analysis["overall"]
    lines = [
        f"# SPEC 11 FP/FN Analysis - {analysis['dataset']}",
        "",
        f"- Guardrail threshold: `{analysis['guardrail_threshold']}`",
        f"- Overall status: `{overall['status']}`",
        f"- FP analysis required: `{'yes' if overall['fp_analysis_required'] else 'no'}`",
        f"- Precision analysis threshold: `{analysis['fp_analysis_drop_threshold']}`",
        f"- Precision fail threshold: `{analysis['precision_drop_tolerance']}`",
        "",
        "## Score Summary",
        "",
        "| score | status | relative Precision drop | new FP | new FN | resolved FN | F1 delta | Average Precision delta |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for score, column in analysis["score_columns"].items():
        drop = column["precision_drop"]
        counts = column["counts"]
        tradeoff = column["tradeoff"]
        lines.append(
            "| "
            + " | ".join(
                [
                    score,
                    drop["status"],
                    _md_float(drop["relative_drop"]),
                    str(counts["new_false_positives"]),
                    str(counts["new_false_negatives"]),
                    str(counts["resolved_false_negatives"]),
                    _md_float(tradeoff["f1_delta"]),
                    _md_float(tradeoff["average_precision_delta"]),
                ]
            )
            + " |"
        )

    for score, column in analysis["score_columns"].items():
        records = column["new_false_positives"]
        if not records and not column["precision_drop"]["fp_analysis_required"]:
            continue
        lines.extend(
            [
                "",
                f"## New False Positives - {score}",
                "",
                "| video | frame | baseline score | improved score | cells | components | rules | top reason |",
                "| --- | ---: | ---: | ---: | --- | --- | --- | --- |",
            ]
        )
        for record in records[:20]:
            lines.append(
                "| "
                + " | ".join(
                    [
                        str(record["video_id"]),
                        str(record["frame_id"]),
                        _md_float(record["baseline_score"]),
                        _md_float(record["improved_score"]),
                        _md_inline_list(record["cell_ids"]),
                        _md_inline_list(record["component_ids"]),
                        _md_inline_list(record["rule_ids"]),
                        _md_escape(str(record["top_reason"])),
                    ]
                )
                + " |"
            )
        if not records:
            lines.append("| n/a |  |  |  |  |  |  | No new false positives. |")

    if analysis["warnings"]:
        lines.extend(["", "## Warnings", ""])
        lines.extend(f"- {warning}" for warning in analysis["warnings"])
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _md_inline_list(values: list[str]) -> str:
    if not values:
        return "n/a"
    return ", ".join(_md_escape(str(value)) for value in values)


def _md_escape(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", " ")


def _md_float(value: Any) -> str:
    if value is None:
        return "n/a"
    return f"{float(value):.6f}"
