from __future__ import annotations

import csv
import json
import tempfile
import unittest
from pathlib import Path

import yaml

from kpdl_anomaly.config import load_anomaly_config
from kpdl_anomaly.io import read_json
from kpdl_anomaly.modeling import train_per_cell
from kpdl_anomaly.schema import METADATA_COLUMNS
from kpdl_anomaly.train import run_train


class ModelingDynamicKIntegrationTest(unittest.TestCase):
    def test_fixed_k_baseline_keeps_configured_cluster_count(self) -> None:
        config = load_anomaly_config(
            _write_config(_base_config(preset="baseline", clusters_per_cell=3, min_samples_per_cell=4)),
            project_root=Path.cwd(),
        )

        result = train_per_cell(
            features_by_cell={"0": _two_cluster_samples(rows_per_cluster=4)},
            cell_ids=["0"],
            config=config,
        )

        trained = result.thresholds["0"]
        self.assertEqual(trained["model_status"], "trained")
        self.assertEqual(trained["num_clusters"], 3)
        self.assertEqual(trained["selected_k"], 3)
        self.assertFalse(trained["dynamic_k_enabled"])
        self.assertEqual(trained["k_selection_status"], "disabled")
        self.assertEqual(trained["k_selection_metric"], "silhouette")
        self.assertEqual(trained["k_sample_count"], 8)
        self.assertEqual(result.k_selection_summary["status_counts"], {"disabled": 1})

    def test_dynamic_k_metadata_is_attached_to_trained_cell(self) -> None:
        config = load_anomaly_config(
            _write_config(
                _base_config(
                    preset="improved",
                    clusters_per_cell=5,
                    min_samples_per_cell=4,
                    dynamic_k={"enabled": True, "min_k": 2, "max_k": 4, "selection_metric": "silhouette", "sample_cap": 20},
                )
            ),
            project_root=Path.cwd(),
        )

        result = train_per_cell(
            features_by_cell={"0": _two_cluster_samples(rows_per_cluster=6)},
            cell_ids=["0"],
            config=config,
        )

        trained = result.thresholds["0"]
        self.assertEqual(trained["model_status"], "trained")
        self.assertTrue(trained["dynamic_k_enabled"])
        self.assertEqual(trained["k_selection_status"], "selected")
        self.assertGreaterEqual(trained["selected_k"], 2)
        self.assertLessEqual(trained["selected_k"], 4)
        self.assertEqual(trained["num_clusters"], trained["selected_k"])
        self.assertEqual(trained["k_sample_count"], 12)
        self.assertEqual(trained["k_sample_count_used"], 12)
        self.assertEqual(trained["k_cache_status"], "miss")
        self.assertIsNone(trained["k_fallback_reason"])
        self.assertTrue(trained["k_candidate_scores"])
        self.assertEqual(result.feature_stats["cells"]["0"]["selected_k"], trained["selected_k"])
        self.assertEqual(result.k_selection_summary["status_counts"], {"selected": 1})

    def test_dynamic_k_fallback_metadata_is_kept_when_metric_is_not_feasible(self) -> None:
        config = load_anomaly_config(
            _write_config(
                _base_config(
                    preset="improved",
                    clusters_per_cell=5,
                    min_samples_per_cell=2,
                    dynamic_k={"enabled": True, "min_k": 3, "max_k": 5, "selection_metric": "silhouette", "sample_cap": 20},
                )
            ),
            project_root=Path.cwd(),
        )

        result = train_per_cell(
            features_by_cell={"0": [[0.0, 0.0], [1.0, 1.0]]},
            cell_ids=["0"],
            config=config,
        )

        trained = result.thresholds["0"]
        self.assertEqual(trained["model_status"], "trained")
        self.assertEqual(trained["num_clusters"], 2)
        self.assertEqual(trained["selected_k"], 2)
        self.assertEqual(trained["k_selection_status"], "fallback")
        self.assertEqual(trained["k_fallback_reason"], "insufficient_samples_for_dynamic_k")
        self.assertEqual(result.k_selection_summary["fallback_reasons"], {"insufficient_samples_for_dynamic_k": 1})

    def test_run_train_writes_fixed_k_metadata_payloads(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            _write_train_dataset(root, _feature_rows(video_ids=["v1"], frames=list(range(6)), cells=["0"]))
            config_path = root / "config.yaml"
            config_path.write_text(
                yaml.safe_dump(
                    _base_config(
                        preset="baseline",
                        clusters_per_cell=3,
                        min_samples_per_cell=4,
                        calibration={"enabled": False},
                    ),
                    sort_keys=False,
                ),
                encoding="utf-8",
            )

            summary = run_train(config_path=config_path, project_root=root)
            manifest = summary["manifest"]
            thresholds = read_json(summary["thresholds_path"])

            self.assertFalse(manifest["dynamic_k"]["dynamic_k_enabled"])
            self.assertEqual(manifest["dynamic_k"]["status_counts"], {"disabled": 1})
            self.assertEqual(thresholds["dynamic_k"]["status_counts"], {"disabled": 1})
            self.assertEqual(thresholds["cells"]["0"]["num_clusters"], 3)
            self.assertEqual(thresholds["cells"]["0"]["selected_k"], 3)

    def test_run_train_writes_dynamic_k_metadata_payloads(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            _write_train_dataset(
                root,
                _feature_rows(video_ids=["v1", "v2"], frames=list(range(6)), cells=["0"]),
            )
            config_path = root / "config.yaml"
            config_path.write_text(
                yaml.safe_dump(
                    _base_config(
                        preset="improved",
                        clusters_per_cell=5,
                        min_samples_per_cell=4,
                        dynamic_k={"enabled": True, "min_k": 2, "max_k": 4, "selection_metric": "silhouette", "sample_cap": 20},
                        calibration={"enabled": False},
                    ),
                    sort_keys=False,
                ),
                encoding="utf-8",
            )

            summary = run_train(config_path=config_path, project_root=root)
            manifest = summary["manifest"]
            thresholds = read_json(summary["thresholds_path"])
            cell = thresholds["cells"]["0"]

            self.assertTrue(manifest["dynamic_k"]["dynamic_k_enabled"])
            self.assertEqual(manifest["dynamic_k"]["status_counts"], {"selected": 1})
            self.assertTrue(summary["dynamic_k"]["dynamic_k_enabled"])
            self.assertEqual(cell["k_selection_status"], "selected")
            self.assertEqual(cell["num_clusters"], cell["selected_k"])
            self.assertEqual(cell["k_selection_metric"], "silhouette")
            self.assertEqual(cell["k_sample_count"], 12)
            self.assertEqual(cell["k_cache_status"], "miss")


def _base_config(
    preset: str,
    clusters_per_cell: int,
    min_samples_per_cell: int,
    dynamic_k: dict[str, object] | None = None,
    calibration: dict[str, object] | None = None,
) -> dict[str, object]:
    config: dict[str, object] = {
        "preset": preset,
        "data": {
            "dataset": "unit_dataset",
            "root": "dataset/unit",
            "train_path": "Train",
            "test_path": "Test",
        },
        "video": {
            "input_type": "frame_sequence",
            "resize_width": 320,
            "resize_height": 240,
        },
        "grid": {"rows": 1, "cols": 1},
        "cube": {"length": 5, "stride": 1},
        "features": {"motion_method": "frame_diff", "direction_bins": 8},
        "output": {
            "root": "preprocessed",
            "model_root": "models",
            "result_root": "results",
        },
        "model": {
            "clusters_per_cell": clusters_per_cell,
            "min_samples_per_cell": min_samples_per_cell,
            "threshold": {"strategy": "percentile", "percentile": 50.0},
        },
        "scoring": {"feature_columns": ["x", "y"]},
    }
    if dynamic_k is not None:
        model = config["model"]
        assert isinstance(model, dict)
        model["dynamic_k"] = dynamic_k
    if calibration is not None:
        config["calibration"] = calibration
    return config


def _two_cluster_samples(rows_per_cluster: int) -> list[list[float]]:
    left = [[float(index) * 0.01, float(index) * 0.01] for index in range(rows_per_cluster)]
    right = [[3.0 + float(index) * 0.01, 3.0 + float(index) * 0.01] for index in range(rows_per_cluster)]
    return left + right


def _feature_rows(video_ids: list[str], frames: list[int], cells: list[str]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for video_id in video_ids:
        for frame in frames:
            for cell_id in cells:
                value = 0.05 * frame if frame < len(frames) // 2 else 3.0 + 0.05 * frame
                rows.append(
                    {
                        "dataset": "unit_dataset",
                        "split": "train",
                        "video_id": video_id,
                        "cube_id": f"{video_id}_{frame:06d}_{frame + 4:06d}",
                        "start_frame_id": str(frame),
                        "end_frame_id": str(frame),
                        "center_frame_id": str(frame),
                        "cell_id": cell_id,
                        "cell_row": "0",
                        "cell_col": cell_id,
                        "x": str(value),
                        "y": str(value + 0.25),
                    }
                )
    return rows


def _write_train_dataset(root: Path, rows: list[dict[str, str]]) -> None:
    dataset_dir = root / "preprocessed" / "unit_dataset"
    dataset_dir.mkdir(parents=True)
    with (dataset_dir / "features_train.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=METADATA_COLUMNS + ["x", "y"])
        writer.writeheader()
        writer.writerows(rows)
    (dataset_dir / "grid.json").write_text(
        json.dumps({"num_cells": 1, "cells": [{"cell_id": "0"}]}),
        encoding="utf-8",
    )
    (dataset_dir / "preprocess_stats.json").write_text(
        json.dumps({"schema": {"version": "test"}, "splits": {"train": {"num_feature_rows": len(rows)}}}),
        encoding="utf-8",
    )


def _write_config(raw: dict[str, object]) -> Path:
    directory = tempfile.TemporaryDirectory()
    path = Path(directory.name) / "config.yaml"
    path.write_text(yaml.safe_dump(raw, sort_keys=False), encoding="utf-8")
    _TEMP_DIRS.append(directory)
    return path


_TEMP_DIRS: list[tempfile.TemporaryDirectory[str]] = []


if __name__ == "__main__":
    unittest.main()
