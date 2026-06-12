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


def test_preprocess_stage_builds_debug_figures() -> None:
    with _temp_project() as root:
        config_path = _write_config(root)
        _write_preprocess_artifacts(root)

        result = VisualizationController(
            VisualizationRequest(config_path=config_path, stage="preprocess", mode=None, max_figures=4),
            project_root=root,
        ).run(show=False)

        assert result.figure_count == 4
        assert result.warnings == ()
        plt.close("all")


def test_train_stage_builds_debug_figures() -> None:
    with _temp_project() as root:
        config_path = _write_config(root)
        _write_train_artifacts(root)

        result = VisualizationController(
            VisualizationRequest(config_path=config_path, stage="train", mode=None, max_figures=4),
            project_root=root,
        ).run(show=False)

        assert result.figure_count == 4
        assert result.warnings == ()
        plt.close("all")


def test_rules_stage_builds_debug_figures() -> None:
    with _temp_project() as root:
        config_path = _write_config(root)
        _write_rules_artifacts(root)

        result = VisualizationController(
            VisualizationRequest(config_path=config_path, stage="rules", mode=None, max_figures=4),
            project_root=root,
        ).run(show=False)

        assert result.figure_count == 4
        assert result.warnings == ()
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


def _write_preprocess_artifacts(root: Path) -> None:
    output = root / "outputs" / "preprocessed" / "demo"
    output.mkdir(parents=True)
    _write_json(
        output / "preprocess_stats.json",
        {
            "splits": {
                "train": {"num_videos": 1, "num_frames": 10, "num_cubes": 6, "num_feature_rows": 24},
                "test": {"num_videos": 1, "num_frames": 8, "num_cubes": 4, "num_feature_rows": 16},
            }
        },
    )
    _write_json(
        output / "grid.json",
        {"rows": 2, "cols": 2, "num_cells": 4, "resized_width": 64, "resized_height": 48},
    )
    rows = [
        {"dataset": "demo", "split": "train", "video_id": "V1", "cube_id": "c1", "center_frame_id": "1", "cell_id": "00_00", "cell_row": "0", "cell_col": "0", "motion_density": "0.1", "brightness_mean": "10"},
        {"dataset": "demo", "split": "train", "video_id": "V1", "cube_id": "c1", "center_frame_id": "1", "cell_id": "00_01", "cell_row": "0", "cell_col": "1", "motion_density": "0.3", "brightness_mean": "20"},
    ]
    _write_csv(output / "features_train.csv", list(rows[0]), rows)
    _write_csv(output / "features_test.csv", list(rows[0]), rows)


def _write_train_artifacts(root: Path) -> None:
    output = root / "outputs" / "models" / "demo"
    output.mkdir(parents=True)
    _write_json(
        output / "model_manifest.json",
        {
            "num_models_trained": 3,
            "num_fallback_cells": 1,
            "dynamic_k": {"selected_k_values": [2, 2, 3, 4]},
        },
    )
    _write_json(
        output / "thresholds.json",
        {
            "cells": {
                "00_00": {"threshold": 0.5},
                "00_01": {"threshold": 0.7},
                "01_00": {"threshold": 0.2},
                "01_01": {"threshold": 0.9},
            }
        },
    )
    _write_json(output / "feature_stats.json", {"feature_columns": ["foreground_ratio"]})
    _write_json(
        output / "calibration_split.json",
        {"train_core_rows_loaded": 10, "calibration_rows_loaded": 2, "invalid_rows": 0},
    )


def _write_rules_artifacts(root: Path) -> None:
    output = root / "outputs" / "rules" / "demo"
    output.mkdir(parents=True)
    _write_json(
        output / "rule_manifest.json",
        {"num_transactions": 20, "num_itemsets": 5, "num_rules": 2},
    )
    _write_json(
        output / "rules.json",
        [
            {"rule_id": "R1", "support": 0.2, "confidence": 0.9, "lift": 1.5},
            {"rule_id": "R2", "support": 0.1, "confidence": 0.8, "lift": 2.0},
        ],
    )
    _write_json(
        output / "token_stats.json",
        {"tokens": [{"token": "density=low", "count": 10}, {"token": "motion=fast", "count": 4}]},
    )
    _write_json(output / "itemsets.json", [])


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
