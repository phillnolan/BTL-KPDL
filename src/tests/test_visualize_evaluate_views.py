from __future__ import annotations

import csv
import json
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

import matplotlib

matplotlib.use("Agg", force=True)

from matplotlib import pyplot as plt
import yaml

from kpdl_visualize.controller import VisualizationController
from kpdl_visualize.schema import VisualizationRequest


def test_test_stage_builds_score_figures() -> None:
    with _temp_project() as root:
        config_path = _write_config(root)
        _write_test_artifacts(root)

        result = VisualizationController(
            VisualizationRequest(config_path=config_path, stage="test", mode=None, max_figures=4, video_id="Test001"),
            project_root=root,
        ).run(show=False)

        assert result.figure_count == 4
        assert result.warnings == ()
        plt.close("all")


def test_evaluate_stage_builds_metric_figures_from_existing_artifacts() -> None:
    with _temp_project() as root:
        config_path = _write_config(root)
        _write_evaluate_artifacts(root)

        result = VisualizationController(
            VisualizationRequest(
                config_path=config_path,
                stage="evaluate",
                mode=None,
                max_figures=4,
                score_column="smoothed_frame_score",
            ),
            project_root=root,
        ).run(show=False)

        assert result.figure_count == 4
        assert result.warnings == ()
        plt.close("all")


def test_evaluate_stage_warns_when_required_artifact_missing() -> None:
    with _temp_project() as root:
        config_path = _write_config(root)
        evaluation_dir = root / "outputs" / "evaluation" / "demo"
        evaluation_dir.mkdir(parents=True)
        _write_json(evaluation_dir / "metrics.json", {"metrics": {}})

        result = VisualizationController(
            VisualizationRequest(config_path=config_path, stage="evaluate", mode=None),
            project_root=root,
        ).run(show=False)

        assert result.figure_count == 0
        assert "frame_labels" in result.warnings[0]


def _write_config(root: Path) -> Path:
    config = {
        "data": {
            "dataset": "demo",
            "root": "dataset/demo",
            "train_path": "Train",
            "test_path": "Test",
        },
        "video": {
            "input_type": "frame_sequence",
            "resize_width": 64,
            "resize_height": 48,
        },
        "grid": {"rows": 2, "cols": 2},
        "cube": {"length": 5, "stride": 1},
        "features": {"motion_method": "frame_diff", "direction_bins": 8},
        "output": {
            "root": "outputs/preprocessed",
            "model_root": "outputs/models",
            "result_root": "outputs/results",
        },
        "model": {
            "type": "minibatch_kmeans",
            "clusters_per_cell": 2,
            "min_samples_per_cell": 5,
        },
        "scoring": {"feature_columns": ["foreground_ratio"]},
        "rules": {"enabled": True, "output_root": "outputs/rules"},
        "evaluation": {"output_root": "outputs/evaluation"},
    }
    path = root / "config.yaml"
    path.write_text(yaml.safe_dump(config), encoding="utf-8")
    return path


def _write_test_artifacts(root: Path) -> None:
    result_dir = root / "outputs" / "results" / "demo"
    result_dir.mkdir(parents=True)
    frame_rows = [
        {
            "dataset": "demo",
            "split": "test",
            "video_id": "Test001",
            "frame_id": "1",
            "frame_score": "0.2",
            "smoothed_frame_score": "0.3",
            "severity": "none",
            "top_cells": '["00_00"]',
            "components": "[]",
        },
        {
            "dataset": "demo",
            "split": "test",
            "video_id": "Test001",
            "frame_id": "2",
            "frame_score": "0.9",
            "smoothed_frame_score": "0.8",
            "severity": "high",
            "top_cells": '["00_01", "01_01"]',
            "components": '[{"component_id": "c1", "score": 0.8}]',
        },
    ]
    _write_csv(result_dir / "frame_scores.csv", list(frame_rows[0]), frame_rows)
    cell_rows = [
        {"dataset": "demo", "split": "test", "video_id": "Test001", "cube_id": "c1", "cell_id": "00_00", "cell_row": "0", "cell_col": "0", "cell_score": "0.2"},
        {"dataset": "demo", "split": "test", "video_id": "Test001", "cube_id": "c1", "cell_id": "00_01", "cell_row": "0", "cell_col": "1", "cell_score": "0.8"},
    ]
    _write_csv(result_dir / "cell_scores.csv", list(cell_rows[0]), cell_rows)
    _write_json(result_dir / "scoring_stats.json", {"severity_counts": {"none": 1, "high": 1}})


def _write_evaluate_artifacts(root: Path) -> None:
    evaluation_dir = root / "outputs" / "evaluation" / "demo"
    evaluation_dir.mkdir(parents=True)
    _write_json(
        evaluation_dir / "metrics.json",
        {
            "metrics": {
                "smoothed_frame_score": {
                    "thresholds": {
                        "medium": {"threshold": 0.5, "tp": 1, "fp": 1, "tn": 1, "fn": 1},
                        "high": {"threshold": 0.8, "tp": 1, "fp": 0, "tn": 2, "fn": 1},
                    }
                }
            }
        },
    )
    rows = [
        {"dataset": "demo", "split": "test", "video_id": "Test001", "frame_id": "1", "label": "0", "smoothed_frame_score": "0.1"},
        {"dataset": "demo", "split": "test", "video_id": "Test001", "frame_id": "2", "label": "0", "smoothed_frame_score": "0.7"},
        {"dataset": "demo", "split": "test", "video_id": "Test001", "frame_id": "3", "label": "1", "smoothed_frame_score": "0.6"},
        {"dataset": "demo", "split": "test", "video_id": "Test001", "frame_id": "4", "label": "1", "smoothed_frame_score": "0.9"},
    ]
    _write_csv(evaluation_dir / "frame_labels.csv", list(rows[0]), rows)
    _write_json(
        evaluation_dir / "fp_fn_analysis.json",
        {"counts": {"new_false_positives": 1, "new_false_negatives": 2}},
    )


def _write_json(path: Path, payload: object) -> None:
    path.write_text(json.dumps(payload), encoding="utf-8")


def _write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


@contextmanager
def _temp_project() -> Iterator[Path]:
    with TemporaryDirectory(dir=Path.cwd()) as directory:
        yield Path(directory)
