from __future__ import annotations

import csv
import tempfile
import unittest
from pathlib import Path
from typing import Any

import numpy as np
import scipy.io as scipy_io
import yaml

from kpdl_anomaly.config import load_anomaly_config
from kpdl_anomaly.evaluate_cli import build_parser
from kpdl_anomaly.evaluation import evaluate_results


class AvenueEvaluationTest(unittest.TestCase):
    def test_auto_label_source_reads_avenue_vol_label_masks(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config = _build_avenue_config(root)
            result_dir = _write_result(root)

            summary = evaluate_results(
                config,
                result_dir=result_dir,
                output_dir=root / "evaluation" / "avenue",
                score_columns=["smoothed_frame_score"],
                label_source="auto",
            )

            labels_path = Path(summary["output_dir"]) / "frame_labels.csv"
            with labels_path.open("r", newline="", encoding="utf-8") as handle:
                label_rows = list(csv.DictReader(handle))

        self.assertEqual(summary["frames"]["labeled_frames"], 3)
        self.assertEqual(summary["frames"]["positive_frames"], 1)
        self.assertEqual(summary["frames"]["label_source_counts"]["avenue_mask"], 3)
        self.assertEqual(summary["ground_truth"]["avenue_mask_videos_loaded"], 1)
        self.assertEqual([row["label"] for row in label_rows], ["0", "1", "0"])
        self.assertTrue(all(row["label_source"] == "avenue_mask" for row in label_rows))

    def test_cli_accepts_avenue_mask_label_source(self) -> None:
        args = build_parser().parse_args(
            [
                "--config",
                "config.yaml",
                "--label-source",
                "avenue_mask",
            ]
        )

        self.assertEqual(args.label_source, "avenue_mask")


def _build_avenue_config(root: Path):
    dataset_root = root / "dataset" / "CUHK-avenue"
    (dataset_root / "testing_videos").mkdir(parents=True)
    label_root = dataset_root / "testing_label_mask"
    label_root.mkdir()
    masks = np.empty((1, 3), dtype=object)
    masks[0, 0] = np.zeros((2, 2), dtype=np.uint8)
    masks[0, 1] = np.array([[0, 1], [0, 0]], dtype=np.uint8)
    masks[0, 2] = np.zeros((2, 2), dtype=np.uint8)
    scipy_io.savemat(label_root / "1_label.mat", {"volLabel": masks})

    config_path = root / "avenue.yaml"
    config_path.write_text(yaml.safe_dump(_config(), sort_keys=False), encoding="utf-8")
    return load_anomaly_config(config_path, project_root=root)


def _write_result(root: Path) -> Path:
    result_dir = root / "results" / "avenue"
    result_dir.mkdir(parents=True)
    rows = [
        {
            "dataset": "avenue",
            "split": "test",
            "video_id": "01",
            "frame_id": str(index),
            "frame_score": f"{score:.8f}",
            "smoothed_frame_score": f"{score:.8f}",
            "severity": "none",
            "top_cells": "[]",
        }
        for index, score in enumerate([0.10, 0.80, 0.20], start=1)
    ]
    with (result_dir / "frame_scores.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return result_dir


def _config() -> dict[str, Any]:
    return {
        "data": {
            "dataset": "avenue",
            "root": "dataset/CUHK-avenue",
            "train_path": "training_videos",
            "test_path": "testing_videos",
        },
        "video": {
            "input_type": "video",
            "resize_width": 320,
            "resize_height": 240,
        },
        "grid": {"rows": 1, "cols": 1},
        "cube": {"length": 5, "stride": 1},
        "features": {"motion_method": "frame_diff", "direction_bins": 8},
        "evaluation": {
            "score_columns": ["smoothed_frame_score"],
            "label_source": "auto",
        },
    }


if __name__ == "__main__":
    unittest.main()
