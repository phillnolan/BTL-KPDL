from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import yaml

from kpdl_anomaly.config import load_anomaly_config
from kpdl_preprocess.config import ConfigError


class AnomalyConfigTest(unittest.TestCase):
    def test_baseline_defaults_keep_legacy_contract(self) -> None:
        config = load_anomaly_config(_write_config(_base_config()), project_root=Path.cwd())

        self.assertEqual(config.preset, "baseline")
        self.assertFalse(config.no_validation_mode)
        self.assertEqual(config.clusters_per_cell, 5)
        self.assertEqual(config.threshold.strategy, "percentile")
        self.assertEqual(config.threshold_percentile, 99.0)
        self.assertFalse(config.dynamic_k.enabled)
        self.assertEqual(config.dynamic_k.min_k, 5)
        self.assertEqual(config.dynamic_k.max_k, 5)
        self.assertEqual(config.cell_filtering.mode, "top_k")
        self.assertEqual(config.top_k_cells, 5)
        self.assertEqual(config.rules.weight_by, "confidence")

    def test_improved_preset_exposes_future_task_contract(self) -> None:
        raw = _base_config()
        raw["preset"] = "improved"

        config = load_anomaly_config(_write_config(raw), project_root=Path.cwd())

        self.assertEqual(config.preset, "improved")
        self.assertEqual(config.threshold.strategy, "adaptive")
        self.assertEqual(config.threshold.percentile, 99.5)
        self.assertEqual(config.threshold.adaptive_factor, 1.2)
        self.assertTrue(config.dynamic_k.enabled)
        self.assertEqual(config.dynamic_k.min_k, 2)
        self.assertEqual(config.dynamic_k.max_k, 8)
        self.assertEqual(config.dynamic_k.selection_metric, "silhouette")
        self.assertEqual(config.dynamic_k.sample_cap, 5000)
        self.assertEqual(config.cell_filtering.mode, "score_threshold")
        self.assertEqual(config.cell_filtering.score_threshold, 0.50)
        self.assertTrue(config.rules.enabled)
        self.assertEqual(config.rules.weight_by, "confidence")
        self.assertEqual(config.evaluation.baseline_preset, "baseline")
        self.assertEqual(config.evaluation.improved_preset, "improved")
        self.assertEqual(config.evaluation.precision_drop_tolerance, 0.15)

    def test_legacy_and_cli_overrides_take_precedence_over_presets(self) -> None:
        raw = _base_config()
        raw["preset"] = "improved"
        raw["model"] = {
            "clusters_per_cell": 7,
            "threshold_percentile": 98.0,
            "threshold_strategy": "sigma",
        }
        raw["scoring"] = {
            "top_k_cells": 3,
            "cell_filtering_mode": "top_k",
        }

        config = load_anomaly_config(
            _write_config(raw),
            project_root=Path.cwd(),
            clusters_per_cell=4,
            threshold_percentile=97.0,
        )

        self.assertEqual(config.clusters_per_cell, 4)
        self.assertEqual(config.threshold.strategy, "sigma")
        self.assertEqual(config.threshold_percentile, 97.0)
        self.assertEqual(config.threshold.percentile, 97.0)
        self.assertEqual(config.top_k_cells, 3)
        self.assertEqual(config.cell_filtering.mode, "top_k")

    def test_invalid_schema_values_raise_config_error(self) -> None:
        raw = _base_config()
        raw["model"] = {"dynamic_k": {"selection_metric": "unknown"}}

        with self.assertRaises(ConfigError):
            load_anomaly_config(_write_config(raw), project_root=Path.cwd())


def _base_config() -> dict[str, object]:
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
            "rows": 2,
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
