from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import numpy as np
import yaml

from kpdl_anomaly.config import load_anomaly_config
from kpdl_anomaly.modeling import train_per_cell
from kpdl_anomaly.thresholds import summarize_distances


class ThresholdStrategyTest(unittest.TestCase):
    def test_percentile_strategy_records_metadata(self) -> None:
        distances = np.array([1.0, 2.0, 3.0, 4.0])

        stats = summarize_distances(distances, percentile=99.0, threshold_floor=0.0)

        self.assertEqual(stats["threshold_strategy"], "percentile")
        self.assertEqual(stats["threshold_source"], "config")
        self.assertEqual(stats["threshold_percentile"], 99.0)
        self.assertAlmostEqual(stats["threshold"], float(np.percentile(distances, 99.0)))
        self.assertEqual(stats["num_threshold_samples"], 4)
        self.assertFalse(stats["adaptive_applied"])

    def test_sigma_strategy_uses_mean_plus_k_std(self) -> None:
        distances = np.array([1.0, 2.0, 3.0, 4.0])

        stats = summarize_distances(
            distances,
            percentile=99.0,
            threshold_floor=0.0,
            strategy="sigma",
            sigma_k=2.0,
        )

        expected = float(np.mean(distances) + 2.0 * np.std(distances))
        self.assertEqual(stats["threshold_strategy"], "sigma")
        self.assertEqual(stats["sigma_k"], 2.0)
        self.assertAlmostEqual(stats["base_threshold"], expected)
        self.assertAlmostEqual(stats["threshold"], expected)

    def test_adaptive_strategy_expands_threshold_for_low_sample_count(self) -> None:
        distances = np.array([1.0, 2.0, 3.0, 4.0])

        stats = summarize_distances(
            distances,
            percentile=50.0,
            threshold_floor=0.0,
            strategy="adaptive",
            adaptive_factor=1.2,
            min_samples_for_adaptive=5,
        )

        self.assertTrue(stats["adaptive_applied"])
        self.assertEqual(stats["adaptive_factor"], 1.2)
        self.assertAlmostEqual(stats["base_threshold"], 2.5)
        self.assertAlmostEqual(stats["threshold"], 3.0)
        self.assertAlmostEqual(stats["final_threshold"], 3.0)

    def test_threshold_floor_applies_after_strategy(self) -> None:
        stats = summarize_distances(
            np.array([0.01, 0.02]),
            percentile=50.0,
            threshold_floor=1.0,
        )

        self.assertEqual(stats["base_threshold"], 0.015)
        self.assertEqual(stats["threshold"], 1.0)
        self.assertEqual(stats["final_threshold"], 1.0)

    def test_empty_distances_preserve_config_metadata(self) -> None:
        stats = summarize_distances(
            np.array([]),
            percentile=99.5,
            threshold_floor=1.0e-9,
            strategy="adaptive",
            sigma_k=2.5,
            adaptive_factor=1.2,
            min_samples_for_adaptive=10,
            parameter_source="no_validation_default",
        )

        self.assertEqual(stats["threshold"], 0.0)
        self.assertEqual(stats["threshold_strategy"], "adaptive")
        self.assertEqual(stats["threshold_source"], "no_validation_default")
        self.assertEqual(stats["threshold_percentile"], 99.5)
        self.assertEqual(stats["sigma_k"], 2.5)
        self.assertEqual(stats["adaptive_factor"], 1.2)
        self.assertFalse(stats["adaptive_applied"])

    def test_train_per_cell_writes_threshold_metadata(self) -> None:
        config = load_anomaly_config(_write_config(_adaptive_config()), project_root=Path.cwd())

        result = train_per_cell(
            features_by_cell={
                "0": [
                    [0.0, 0.0],
                    [0.1, 0.2],
                    [3.0, 3.0],
                ]
            },
            cell_ids=["0", "1"],
            config=config,
        )

        trained = result.thresholds["0"]
        self.assertEqual(trained["model_status"], "trained")
        self.assertEqual(trained["threshold_strategy"], "adaptive")
        self.assertEqual(trained["threshold_source"], "config")
        self.assertEqual(trained["threshold_percentile"], 50.0)
        self.assertEqual(trained["num_train_samples"], 3)
        self.assertEqual(trained["num_threshold_samples"], 3)
        self.assertTrue(trained["adaptive_applied"])
        self.assertEqual(trained["adaptive_factor"], 1.2)
        self.assertEqual(trained["threshold"], trained["final_threshold"])

        fallback = result.thresholds["1"]
        self.assertEqual(fallback["model_status"], "insufficient_samples")
        self.assertEqual(fallback["threshold_strategy"], "adaptive")
        self.assertEqual(fallback["threshold_source"], "fallback")
        self.assertEqual(fallback["adaptive_factor"], 1.2)
        self.assertEqual(fallback["num_threshold_samples"], 0)


def _adaptive_config() -> dict[str, object]:
    return {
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
        "grid": {
            "rows": 1,
            "cols": 2,
        },
        "cube": {
            "length": 5,
            "stride": 1,
        },
        "features": {
            "motion_method": "frame_diff",
            "direction_bins": 8,
        },
        "model": {
            "clusters_per_cell": 2,
            "min_samples_per_cell": 3,
            "threshold": {
                "strategy": "adaptive",
                "percentile": 50.0,
                "sigma_k": 2.0,
                "adaptive_factor": 1.2,
                "min_samples_for_adaptive": 4,
            },
        },
        "scoring": {
            "feature_columns": ["x", "y"],
        },
    }


def _write_config(raw: dict[str, object]) -> Path:
    directory = tempfile.TemporaryDirectory()
    path = Path(directory.name) / "config.yaml"
    path.write_text(yaml.safe_dump(raw, sort_keys=False), encoding="utf-8")
    _TEMP_DIRS.append(directory)
    return path


_TEMP_DIRS: list[tempfile.TemporaryDirectory[str]] = []


if __name__ == "__main__":
    unittest.main()
