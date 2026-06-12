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


def test_full_mode_uses_prioritized_figures_and_honors_max() -> None:
    with _temp_project() as root:
        config_path = _write_config(root)
        _write_all_artifacts(root)

        result = VisualizationController(
            VisualizationRequest(config_path=config_path, mode="full", max_figures=5),
            project_root=root,
        ).run(show=False)

        assert result.figure_count == 5
        assert any("test: skipped because --max-figures=5 was reached" in warning for warning in result.warnings)
        assert any("evaluate: skipped because --max-figures=5 was reached" in warning for warning in result.warnings)
        plt.close("all")


def test_full_mode_reports_missing_stage_artifacts() -> None:
    with _temp_project() as root:
        config_path = _write_config(root)
        _write_preprocess_artifacts(root)

        result = VisualizationController(
            VisualizationRequest(config_path=config_path, mode="full", max_figures=8),
            project_root=root,
        ).run(show=False)

        assert result.figure_count == 2
        assert any("train: skipped because missing artifact" in warning for warning in result.warnings)
        assert any("evaluate: skipped because missing artifact" in warning for warning in result.warnings)
        plt.close("all")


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


def _write_all_artifacts(root: Path) -> None:
    _write_preprocess_artifacts(root)
    model_dir = root / "outputs" / "models" / "demo"
    model_dir.mkdir(parents=True)
    _write_json(model_dir / "model_manifest.json", {"dynamic_k": {"selected_k_values": [2, 3]}})
    _write_json(model_dir / "thresholds.json", {"cells": {"00_00": {"threshold": 0.4}}})
    rules_dir = root / "outputs" / "rules" / "demo"
    rules_dir.mkdir(parents=True)
    _write_json(rules_dir / "rules.json", [{"rule_id": "R1", "support": 0.1, "confidence": 0.8, "lift": 1.4}])
    result_dir = root / "outputs" / "results" / "demo"
    result_dir.mkdir(parents=True)
    _write_csv(
        result_dir / "frame_scores.csv",
        ["dataset", "split", "video_id", "frame_id", "frame_score", "smoothed_frame_score", "top_cells"],
        [
            {
                "dataset": "demo",
                "split": "test",
                "video_id": "Test001",
                "frame_id": "1",
                "frame_score": "0.2",
                "smoothed_frame_score": "0.2",
                "top_cells": '["00_00"]',
            }
        ],
    )
    evaluation_dir = root / "outputs" / "evaluation" / "demo"
    evaluation_dir.mkdir(parents=True)
    _write_json(
        evaluation_dir / "metrics.json",
        {
            "metrics": {
                "smoothed_frame_score": {
                    "thresholds": {
                        "medium": {"threshold": 0.5, "tp": 1, "fp": 0, "tn": 1, "fn": 0},
                        "high": {"threshold": 0.8, "tp": 1, "fp": 0, "tn": 1, "fn": 0},
                    }
                }
            }
        },
    )
    _write_csv(
        evaluation_dir / "frame_labels.csv",
        ["dataset", "split", "video_id", "frame_id", "label", "smoothed_frame_score"],
        [
            {"dataset": "demo", "split": "test", "video_id": "Test001", "frame_id": "1", "label": "0", "smoothed_frame_score": "0.2"},
            {"dataset": "demo", "split": "test", "video_id": "Test001", "frame_id": "2", "label": "1", "smoothed_frame_score": "0.9"},
        ],
    )


def _write_preprocess_artifacts(root: Path) -> None:
    output = root / "outputs" / "preprocessed" / "demo"
    output.mkdir(parents=True)
    _write_json(
        output / "preprocess_stats.json",
        {"splits": {"train": {"num_videos": 1, "num_frames": 10, "num_cubes": 6, "num_feature_rows": 24}}},
    )
    _write_json(output / "grid.json", {"rows": 2, "cols": 2, "resized_width": 64, "resized_height": 48})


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
