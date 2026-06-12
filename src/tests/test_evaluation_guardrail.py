from __future__ import annotations

import csv
import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

import yaml

from kpdl_anomaly.config import load_anomaly_config
from kpdl_anomaly.evaluate_cli import build_parser
from kpdl_anomaly.evaluation import compare_evaluation_results


class EvaluationGuardrailTest(unittest.TestCase):
    def test_compare_baseline_improved_passes_recall_and_precision_guardrail(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config = _build_config(root)
            baseline_dir = _write_result(
                root,
                "baseline",
                scores=[0.10, 0.80, 0.40, 0.60],
                threshold_source="config",
                no_validation_mode=False,
            )
            improved_dir = _write_result(
                root,
                "improved",
                scores=[0.10, 0.80, 0.90, 0.60],
                threshold_source="no_validation_default",
                no_validation_mode=True,
            )

            summary = compare_evaluation_results(
                config,
                baseline_result_dir=baseline_dir,
                improved_result_dir=improved_dir,
                output_dir=root / "evaluation" / "compare_pass",
                score_columns=["smoothed_frame_score"],
                label_source="interval",
            )
            comparison_path_exists = (Path(summary["output_dir"]) / "comparison.json").exists()
            comparison_summary_exists = (Path(summary["output_dir"]) / "comparison_summary.md").exists()

        comparison = summary["comparisons"]["smoothed_frame_score"]
        guardrail = comparison["guardrail"]
        self.assertTrue(summary["guardrail"]["pass"])
        self.assertTrue(guardrail["recall_pass"])
        self.assertTrue(guardrail["precision_pass"])
        self.assertAlmostEqual(guardrail["recall_baseline"], 0.5)
        self.assertAlmostEqual(guardrail["recall_improved"], 1.0)
        self.assertAlmostEqual(guardrail["precision_required"], 0.85)
        self.assertGreater(comparison["threshold_metrics"]["delta"]["f1"], 0.0)
        self.assertIsNotNone(comparison["ranking_metrics"]["delta"]["roc_auc"])
        self.assertIsNotNone(comparison["ranking_metrics"]["delta"]["average_precision"])
        self.assertEqual(summary["baseline"]["parameter_sources"]["threshold_source"], "config")
        self.assertEqual(summary["improved"]["parameter_sources"]["threshold_source"], "no_validation_default")
        self.assertTrue(comparison_path_exists)
        self.assertTrue(comparison_summary_exists)

    def test_compare_fails_when_precision_drops_below_guardrail(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config = _build_config(root)
            baseline_dir = _write_result(root, "baseline", scores=[0.10, 0.80, 0.40, 0.60])
            noisy_dir = _write_result(root, "noisy", scores=[0.80, 0.90, 0.90, 0.80])

            summary = compare_evaluation_results(
                config,
                baseline_result_dir=baseline_dir,
                improved_result_dir=noisy_dir,
                output_dir=root / "evaluation" / "compare_fail",
                score_columns=["smoothed_frame_score"],
                label_source="interval",
            )

        guardrail = summary["comparisons"]["smoothed_frame_score"]["guardrail"]
        self.assertFalse(summary["guardrail"]["pass"])
        self.assertTrue(guardrail["recall_pass"])
        self.assertFalse(guardrail["precision_pass"])
        self.assertAlmostEqual(guardrail["precision_improved"], 0.5)

    def test_cli_accepts_baseline_and_improved_result_arguments(self) -> None:
        parser = build_parser()

        args = parser.parse_args(
            [
                "--config",
                "config.yaml",
                "--baseline-results",
                "outputs/results/baseline",
                "--improved-results",
                "outputs/results/improved",
                "--guardrail-threshold",
                "medium",
            ]
        )

        self.assertEqual(args.baseline_results, "outputs/results/baseline")
        self.assertEqual(args.improved_results, "outputs/results/improved")
        self.assertEqual(args.guardrail_threshold, "medium")


def _build_config(root: Path):
    test_root = root / "dataset" / "unit" / "Test"
    (test_root / "v1").mkdir(parents=True)
    (test_root / "ground_truth.m").write_text("gt_frame = [2:3]\n", encoding="utf-8")
    config_path = root / "config.yaml"
    config_path.write_text(yaml.safe_dump(_config(), sort_keys=False), encoding="utf-8")
    return load_anomaly_config(config_path, project_root=root)


def _write_result(
    root: Path,
    name: str,
    scores: list[float],
    threshold_source: str = "config",
    no_validation_mode: bool = False,
) -> Path:
    result_dir = root / "results" / name
    result_dir.mkdir(parents=True)
    model_dir = root / "models" / name
    model_dir.mkdir(parents=True)
    rows = [
        {
            "dataset": "unit_dataset",
            "split": "test",
            "video_id": "v1",
            "frame_id": str(index),
            "frame_score": f"{score:.8f}",
            "smoothed_frame_score": f"{score:.8f}",
            "severity": "high" if score >= 0.90 else "medium" if score >= 0.70 else "none",
            "top_cells": "[]",
        }
        for index, score in enumerate(scores, start=1)
    ]
    with (result_dir / "frame_scores.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (result_dir / "scoring_stats.json").write_text(
        json.dumps({"model_dir": str(model_dir.relative_to(root))}, ensure_ascii=False),
        encoding="utf-8",
    )
    (model_dir / "model_manifest.json").write_text(
        json.dumps(
            {
                "threshold_source": threshold_source,
                "configured_no_validation_mode": no_validation_mode,
                "effective_no_validation_mode": no_validation_mode,
                "calibration_split": {
                    "split_method": "no_validation_mode" if no_validation_mode else "video",
                    "calibration_rows_loaded": 0 if no_validation_mode else 2,
                },
                "dynamic_k": {"enabled_cells": 0},
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return result_dir


def _config() -> dict[str, Any]:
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
        "evaluation": {
            "score_columns": ["smoothed_frame_score"],
            "label_source": "interval",
            "precision_drop_tolerance": 0.15,
        },
    }


if __name__ == "__main__":
    unittest.main()
