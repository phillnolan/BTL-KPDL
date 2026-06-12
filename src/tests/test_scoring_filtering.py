from __future__ import annotations

import csv
import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import yaml

from kpdl_anomaly.config import load_anomaly_config
from kpdl_anomaly.schema import METADATA_COLUMNS
from kpdl_anomaly.scoring import score_features


class IdentityScaler:
    def transform(self, values: Any) -> np.ndarray:
        return np.asarray(values, dtype=np.float64)


class FirstFeatureDistanceModel:
    def transform(self, values: Any) -> np.ndarray:
        array = np.asarray(values, dtype=np.float64)
        return np.abs(array[:, :1])


class ScoringFilteringTest(unittest.TestCase):
    def test_top_k_filtering_keeps_baseline_limit_and_contribution_contract(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config, model_dir = _build_scoring_fixture(root, mode="top_k", top_k=2, threshold=0.25)

            stats = score_features(config, model_dir=model_dir, result_dir=root / "results" / "top_k")
            row = _read_single_frame(root / "results" / "top_k" / "frame_scores.csv")

            self.assertEqual(json.loads(row["top_cells"]), ["4", "3"])
            contributions = json.loads(row["cell_contributions"])
            self.assertEqual([entry["cell_id"] for entry in contributions], ["4", "3"])
            self.assertEqual({entry["source"] for entry in contributions}, {"top_k"})
            self.assertTrue(all("score" in entry for entry in contributions))
            self.assertTrue(all("threshold" in entry for entry in contributions))
            self.assertTrue(all("contribution" in entry for entry in contributions))
            self.assertEqual(stats["cell_filtering"]["mode"], "top_k")
            self.assertEqual(stats["cell_filtering"]["selected_cells_per_frame"]["max"], 2.0)
            self.assertTrue(json.loads(row["components"]))
            self.assertGreater(float(row["component_score"]), 0.0)
            explanation_types = {entry["contribution_type"] for entry in json.loads(row["explanation_contributions"])}
            self.assertIn("distance", explanation_types)
            self.assertIn("component", explanation_types)

    def test_score_threshold_keeps_all_cells_above_threshold_even_when_over_top_k(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config, model_dir = _build_scoring_fixture(root, mode="score_threshold", top_k=2, threshold=0.25)

            stats = score_features(config, model_dir=model_dir, result_dir=root / "results" / "threshold")
            row = _read_single_frame(root / "results" / "threshold" / "frame_scores.csv")

            top_cells = json.loads(row["top_cells"])
            contributions = json.loads(row["cell_contributions"])
            self.assertEqual(top_cells, ["4", "3", "2", "1"])
            self.assertEqual([entry["cell_id"] for entry in contributions], top_cells)
            self.assertEqual({entry["source"] for entry in contributions}, {"score_threshold"})
            self.assertTrue(all(entry["threshold"] == 0.25 for entry in contributions))
            self.assertEqual(len(contributions), 4)
            self.assertTrue(all(entry["component_id"] for entry in contributions))
            self.assertTrue(json.loads(row["components"]))
            self.assertGreater(float(row["component_score"]), 0.0)
            explanation_types = {entry["contribution_type"] for entry in json.loads(row["explanation_contributions"])}
            self.assertIn("distance", explanation_types)
            self.assertIn("component", explanation_types)
            self.assertEqual(stats["cell_filtering"]["mode"], "score_threshold")
            self.assertEqual(stats["cell_filtering"]["selected_cells_per_frame"]["max"], 4.0)


def _build_scoring_fixture(
    root: Path,
    mode: str,
    top_k: int,
    threshold: float,
):
    dataset_dir = root / "preprocessed" / "unit_dataset"
    dataset_dir.mkdir(parents=True)
    rows = [
        _feature_row(cell_id=str(cell_id), x=value)
        for cell_id, value in enumerate([0.2, 0.6, 0.8, 1.0, 1.2])
    ]
    with (dataset_dir / "features_test.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=METADATA_COLUMNS + ["x", "y"])
        writer.writeheader()
        writer.writerows(rows)

    config_path = root / "config.yaml"
    config_path.write_text(
        yaml.safe_dump(_config(mode=mode, top_k=top_k, threshold=threshold), sort_keys=False),
        encoding="utf-8",
    )
    config = load_anomaly_config(config_path, project_root=root)

    model_dir = root / "models" / "unit_dataset"
    model_dir.mkdir(parents=True)
    cells = [str(cell_id) for cell_id in range(5)]
    (model_dir / "model_manifest.json").write_text(
        json.dumps({"dataset": "unit_dataset", "feature_columns": ["x", "y"]}),
        encoding="utf-8",
    )
    (model_dir / "thresholds.json").write_text(
        json.dumps({"cells": {cell_id: {"threshold": 1.0} for cell_id in cells}}),
        encoding="utf-8",
    )
    joblib.dump({cell_id: FirstFeatureDistanceModel() for cell_id in cells}, model_dir / "cell_models.joblib")
    joblib.dump({cell_id: IdentityScaler() for cell_id in cells}, model_dir / "cell_scalers.joblib")
    return config, model_dir


def _feature_row(cell_id: str, x: float) -> dict[str, str]:
    return {
        "dataset": "unit_dataset",
        "split": "test",
        "video_id": "v1",
        "cube_id": "v1_000000_000004",
        "start_frame_id": "0",
        "end_frame_id": "0",
        "center_frame_id": "0",
        "cell_id": cell_id,
        "cell_row": "0",
        "cell_col": cell_id,
        "x": str(x),
        "y": "0.0",
    }


def _config(mode: str, top_k: int, threshold: float) -> dict[str, Any]:
    return {
        "preset": "baseline",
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
        "grid": {"rows": 1, "cols": 5},
        "cube": {"length": 5, "stride": 1},
        "features": {"motion_method": "frame_diff", "direction_bins": 8},
        "output": {
            "root": "preprocessed",
            "model_root": "models",
            "result_root": "results",
        },
        "model": {"clusters_per_cell": 1},
        "scoring": {
            "feature_columns": ["x", "y"],
            "cluster_weight": 1.0,
            "temporal_weight": 0.0,
            "rare_token_weight": 0.0,
            "rule_weight": 0.0,
            "top_k_cells": top_k,
            "cell_filtering_mode": mode,
            "cell_score_threshold": threshold,
        },
    }


def _read_single_frame(path: Path) -> dict[str, str]:
    with path.open("r", newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    if len(rows) != 1:
        raise AssertionError(f"Expected one frame row, got {len(rows)}")
    return rows[0]


if __name__ == "__main__":
    unittest.main()
