from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import numpy as np
import yaml

from kpdl_anomaly.config import load_anomaly_config
from kpdl_anomaly.dynamic_k import build_dynamic_k_cache_key, hash_training_values, select_dynamic_k


class DynamicKTest(unittest.TestCase):
    def test_silhouette_selects_k_within_configured_range(self) -> None:
        config = _load_config(metric="silhouette", sample_cap=100, min_k=2, max_k=4)
        values = _clustered_values()

        result = select_dynamic_k(values, config, cell_id="0")

        self.assertEqual(result.status, "selected")
        self.assertGreaterEqual(result.selected_k, 2)
        self.assertLessEqual(result.selected_k, 4)
        self.assertEqual(result.selection_metric, "silhouette")
        self.assertEqual(result.sample_count, len(values))
        self.assertEqual(result.sample_count_used, len(values))
        self.assertTrue(result.candidate_scores)
        self.assertIsNone(result.fallback_reason)

    def test_elbow_metric_selects_k_within_range(self) -> None:
        config = _load_config(metric="elbow", sample_cap=100, min_k=2, max_k=5)
        values = _clustered_values()

        result = select_dynamic_k(values, config, cell_id="0")

        self.assertEqual(result.status, "selected")
        self.assertGreaterEqual(result.selected_k, 2)
        self.assertLessEqual(result.selected_k, 5)
        self.assertEqual(result.selection_metric, "elbow")
        self.assertTrue(result.candidate_scores)

    def test_sample_cap_limits_k_selection_rows(self) -> None:
        config = _load_config(metric="silhouette", sample_cap=10, min_k=2, max_k=3)
        values = _clustered_values(rows_per_cluster=20)

        result = select_dynamic_k(values, config, cell_id="0")

        self.assertEqual(result.sample_count, 40)
        self.assertEqual(result.sample_count_used, 10)
        self.assertEqual(result.sample_cap, 10)

    def test_fallback_when_metric_is_not_feasible(self) -> None:
        config = _load_config(metric="silhouette", sample_cap=10, min_k=3, max_k=5, clusters_per_cell=5)
        values = np.array([[0.0, 0.0], [1.0, 1.0]], dtype=np.float64)

        result = select_dynamic_k(values, config, cell_id="0")

        self.assertEqual(result.status, "fallback")
        self.assertEqual(result.selected_k, 2)
        self.assertEqual(result.fallback_reason, "insufficient_samples_for_dynamic_k")
        self.assertFalse(result.candidate_scores)

    def test_cache_key_is_stable_and_includes_data_hash(self) -> None:
        values = _clustered_values()
        data_hash = hash_training_values(values)

        key_a = build_dynamic_k_cache_key(
            dataset="unit",
            cell_id="0",
            feature_columns=["x", "y"],
            random_state=10,
            min_k=2,
            max_k=4,
            selection_metric="silhouette",
            sample_cap=100,
            data_hash=data_hash,
        )
        key_b = build_dynamic_k_cache_key(
            dataset="unit",
            cell_id="0",
            feature_columns=["x", "y"],
            random_state=10,
            min_k=2,
            max_k=4,
            selection_metric="silhouette",
            sample_cap=100,
            data_hash=data_hash,
        )
        key_c = build_dynamic_k_cache_key(
            dataset="unit",
            cell_id="0",
            feature_columns=["x", "y"],
            random_state=10,
            min_k=2,
            max_k=5,
            selection_metric="silhouette",
            sample_cap=100,
            data_hash=data_hash,
        )

        self.assertEqual(key_a, key_b)
        self.assertNotEqual(key_a, key_c)
        self.assertTrue(key_a.startswith("dynamic-k:"))

    def test_hash_and_selection_are_stable_when_rows_are_shuffled(self) -> None:
        config = _load_config(metric="silhouette", sample_cap=10, min_k=2, max_k=4)
        values = _clustered_values(rows_per_cluster=10)
        shuffled = values[::-1].copy()

        result_a = select_dynamic_k(values, config, cell_id="0")
        result_b = select_dynamic_k(shuffled, config, cell_id="0")

        self.assertEqual(hash_training_values(values), hash_training_values(shuffled))
        self.assertEqual(result_a.cache_key, result_b.cache_key)
        self.assertEqual(result_a.selected_k, result_b.selected_k)

    def test_duplicate_values_fallback_when_unique_samples_are_insufficient(self) -> None:
        config = _load_config(metric="silhouette", sample_cap=10, min_k=2, max_k=4)
        values = np.zeros((6, 2), dtype=np.float64)

        result = select_dynamic_k(values, config, cell_id="0")

        self.assertEqual(result.status, "fallback")
        self.assertEqual(result.fallback_reason, "metric_not_feasible")

    def test_disabled_dynamic_k_has_not_applicable_cache_status(self) -> None:
        config = _load_config(metric="silhouette", sample_cap=10, min_k=2, max_k=4, dynamic_enabled=False)
        values = _clustered_values(rows_per_cluster=4)

        result = select_dynamic_k(values, config, cell_id="0")

        self.assertEqual(result.status, "disabled")
        self.assertEqual(result.selected_k, 5)
        self.assertEqual(result.cache_status, "not_applicable")
        self.assertIsNone(result.fallback_reason)


def _clustered_values(rows_per_cluster: int = 12) -> np.ndarray:
    rng = np.random.default_rng(10)
    cluster_a = rng.normal(loc=[0.0, 0.0], scale=0.05, size=(rows_per_cluster, 2))
    cluster_b = rng.normal(loc=[3.0, 3.0], scale=0.05, size=(rows_per_cluster, 2))
    return np.vstack([cluster_a, cluster_b]).astype(np.float64)


def _load_config(
    metric: str,
    sample_cap: int,
    min_k: int,
    max_k: int,
    clusters_per_cell: int = 5,
    dynamic_enabled: bool = True,
):
    raw = {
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
        "model": {
            "clusters_per_cell": clusters_per_cell,
            "dynamic_k": {
                "enabled": dynamic_enabled,
                "min_k": min_k,
                "max_k": max_k,
                "selection_metric": metric,
                "sample_cap": sample_cap,
            },
        },
        "scoring": {"feature_columns": ["x", "y"]},
    }
    directory = tempfile.TemporaryDirectory()
    path = Path(directory.name) / "config.yaml"
    path.write_text(yaml.safe_dump(raw, sort_keys=False), encoding="utf-8")
    _TEMP_DIRS.append(directory)
    return load_anomaly_config(path, project_root=Path.cwd())


_TEMP_DIRS: list[tempfile.TemporaryDirectory[str]] = []


if __name__ == "__main__":
    unittest.main()
