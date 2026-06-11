from __future__ import annotations

import csv
import json
import tempfile
import unittest
from pathlib import Path

import yaml

from kpdl_anomaly.calibration import CalibrationSettings, resolve_calibration_settings, split_train_features
from kpdl_anomaly.schema import METADATA_COLUMNS
from kpdl_anomaly.train import run_train


class CalibrationSplitTest(unittest.TestCase):
    def test_video_split_keeps_whole_videos_together(self) -> None:
        path = _write_features(_rows(["v1", "v2"], frames=[0, 1], cells=["0"]))
        settings = CalibrationSettings(True, 0.5, 2, 2, "video")

        result = split_train_features(path, ["x", "y"], settings)

        self.assertFalse(result.no_validation_mode)
        self.assertEqual(result.split_method, "video")
        self.assertEqual(result.metadata["video_ids_train_core"], ["v1"])
        self.assertEqual(result.metadata["video_ids_calibration"], ["v2"])
        self.assertEqual(result.train_core_rows_loaded, 2)
        self.assertEqual(result.calibration_rows_loaded, 2)

    def test_time_split_keeps_frame_blocks_together(self) -> None:
        path = _write_features(_rows(["v1"], frames=[0, 1, 2, 3], cells=["0", "1"]))
        settings = CalibrationSettings(True, 0.25, 4, 2, "video")

        result = split_train_features(path, ["x", "y"], settings)

        self.assertFalse(result.no_validation_mode)
        self.assertEqual(result.split_method, "time_block")
        self.assertEqual(result.train_core_rows_loaded, 6)
        self.assertEqual(result.calibration_rows_loaded, 2)
        self.assertEqual(set(result.calibration_by_cell), {"0", "1"})

    def test_missing_video_and_time_can_be_inferred_from_cube_id(self) -> None:
        rows = []
        for video in ["sceneA", "sceneB"]:
            for frame in [0, 1]:
                rows.append(
                    _row(
                        video_id="",
                        cube_id=f"{video}_{frame:06d}_{frame + 4:06d}",
                        center_frame_id="",
                        cell_id="0",
                    )
                )
        path = _write_features(rows)
        settings = CalibrationSettings(True, 0.5, 2, 2, "video")

        result = split_train_features(path, ["x", "y"], settings)

        self.assertEqual(result.split_method, "video")
        self.assertEqual(result.metadata["video_ids_train_core"], ["sceneA"])
        self.assertEqual(result.metadata["video_ids_calibration"], ["sceneB"])

    def test_no_validation_mode_when_data_is_too_small(self) -> None:
        path = _write_features(_rows(["v1"], frames=[0], cells=["0"]))
        settings = CalibrationSettings(True, 0.5, 2, 1, "video")

        result = split_train_features(path, ["x", "y"], settings)

        self.assertTrue(result.no_validation_mode)
        self.assertEqual(result.split_method, "no_validation_mode")
        self.assertEqual(result.reason, "insufficient_rows")
        self.assertEqual(result.train_core_rows_loaded, 1)
        self.assertEqual(result.calibration_rows_loaded, 0)
        self.assertEqual(result.threshold_source, "no_validation_default")

    def test_no_validation_flag_disables_calibration_settings(self) -> None:
        settings = resolve_calibration_settings(
            {"preset": "improved", "no_validation_mode": True, "calibration": {"enabled": True}},
            "improved",
        )

        self.assertFalse(settings.enabled)

    def test_run_train_writes_calibration_metadata_without_test_data(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dataset_dir = root / "preprocessed" / "unit_dataset"
            dataset_dir.mkdir(parents=True)
            _write_features(
                _rows(["v1", "v2"], frames=[0, 1, 2], cells=["0"]),
                path=dataset_dir / "features_train.csv",
            )
            (dataset_dir / "grid.json").write_text(
                json.dumps({"num_cells": 1, "cells": [{"cell_id": "0"}]}),
                encoding="utf-8",
            )
            (dataset_dir / "preprocess_stats.json").write_text(
                json.dumps({"schema": {"version": "test"}, "splits": {"train": {"num_feature_rows": 6}}}),
                encoding="utf-8",
            )
            config_path = root / "config.yaml"
            config_path.write_text(yaml.safe_dump(_train_config(), sort_keys=False), encoding="utf-8")

            summary = run_train(config_path=config_path, project_root=root)
            manifest = summary["manifest"]
            calibration_path = Path(summary["calibration_split_path"])

            self.assertTrue(calibration_path.exists())
            self.assertFalse(manifest["effective_no_validation_mode"])
            self.assertEqual(manifest["calibration_split"]["split_method"], "video")
            self.assertEqual(manifest["train_rows_loaded"], 3)
            self.assertEqual(manifest["calibration_rows_loaded"], 3)
            self.assertEqual(manifest["threshold_source"], "config")
            self.assertEqual(manifest["train_feature_path"], str(dataset_dir / "features_train.csv"))


def _rows(video_ids: list[str], frames: list[int], cells: list[str]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for video_id in video_ids:
        for frame in frames:
            for cell_id in cells:
                rows.append(_row(video_id=video_id, center_frame_id=str(frame), cell_id=cell_id))
    return rows


def _row(
    video_id: str,
    cell_id: str,
    center_frame_id: str,
    cube_id: str | None = None,
) -> dict[str, str]:
    return {
        "dataset": "unit_dataset",
        "split": "train",
        "video_id": video_id,
        "cube_id": cube_id or f"{video_id}_{center_frame_id or '0'}",
        "start_frame_id": center_frame_id,
        "end_frame_id": center_frame_id,
        "center_frame_id": center_frame_id,
        "cell_id": cell_id,
        "cell_row": "0",
        "cell_col": cell_id,
        "x": str(float(int(cell_id) + int(center_frame_id or 0))),
        "y": str(float(int(cell_id) + int(center_frame_id or 0)) + 0.5),
    }


def _write_features(rows: list[dict[str, str]], path: Path | None = None) -> Path:
    directory: tempfile.TemporaryDirectory[str] | None = None
    if path is None:
        directory = tempfile.TemporaryDirectory()
        path = Path(directory.name) / "features_train.csv"
        _TEMP_DIRS.append(directory)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=METADATA_COLUMNS + ["x", "y"])
        writer.writeheader()
        writer.writerows(rows)
    return path


def _train_config() -> dict[str, object]:
    return {
        "preset": "improved",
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
            "clusters_per_cell": 2,
            "min_samples_per_cell": 3,
            "threshold": {"strategy": "percentile", "percentile": 50.0},
        },
        "scoring": {"feature_columns": ["x", "y"]},
        "calibration": {
            "enabled": True,
            "fraction": 0.5,
            "min_train_core_rows": 3,
            "min_calibration_rows": 3,
            "prefer": "video",
        },
    }


_TEMP_DIRS: list[tempfile.TemporaryDirectory[str]] = []


if __name__ == "__main__":
    unittest.main()
