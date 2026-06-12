from __future__ import annotations

import csv
import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

import yaml

from kpdl_anomaly.config import load_anomaly_config
from kpdl_anomaly.evaluation import _precision_drop_status, compare_evaluation_results


class EvaluationFpFnAnalysisTest(unittest.TestCase):
    def test_precision_drop_status_thresholds(self) -> None:
        below = _precision_drop_status(1.0, 0.96, analysis_threshold=0.05, fail_threshold=0.15)
        warning = _precision_drop_status(1.0, 0.90, analysis_threshold=0.05, fail_threshold=0.15)
        fail = _precision_drop_status(1.0, 0.84, analysis_threshold=0.05, fail_threshold=0.15)

        self.assertEqual(below["status"], "pass")
        self.assertFalse(below["fp_analysis_required"])
        self.assertEqual(warning["status"], "warning")
        self.assertTrue(warning["fp_analysis_required"])
        self.assertEqual(fail["status"], "fail")
        self.assertTrue(fail["fp_analysis_required"])

    def test_compare_outputs_new_false_positive_details_and_tradeoff(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config = _build_config(root)
            baseline_dir = _write_result(root, "baseline", scores=[0.10, 0.80, 0.40, 0.10])
            improved_dir = _write_result(
                root,
                "improved",
                scores=[0.80, 0.90, 0.90, 0.80],
                explanations_by_frame={
                    1: [_rule_explanation("cell_1", "component_001", "R_FP_1", 0.80)],
                    4: [_rule_explanation("cell_4", "component_002", "R_FP_4", 0.78)],
                },
            )

            summary = compare_evaluation_results(
                config,
                baseline_result_dir=baseline_dir,
                improved_result_dir=improved_dir,
                output_dir=root / "evaluation" / "compare_fp",
                score_columns=["smoothed_frame_score"],
                label_source="interval",
            )
            output_dir = Path(summary["output_dir"])
            analysis_json_exists = (output_dir / "fp_fn_analysis.json").exists()
            analysis_rows_exists = (output_dir / "fp_fn_analysis_rows.csv").exists()
            analysis_summary_exists = (output_dir / "fp_fn_analysis_summary.md").exists()

        analysis = summary["fp_fn_analysis"]["score_columns"]["smoothed_frame_score"]
        new_fp = analysis["new_false_positives"]
        resolved_fn = analysis["resolved_false_negatives"]

        self.assertEqual(analysis["precision_drop"]["status"], "fail")
        self.assertTrue(analysis["precision_drop"]["fp_analysis_required"])
        self.assertEqual(analysis["counts"]["new_false_positives"], 2)
        self.assertEqual(analysis["counts"]["resolved_false_negatives"], 1)
        self.assertEqual(len(new_fp), 2)
        self.assertEqual(new_fp[0]["video_id"], "v1")
        self.assertEqual(new_fp[0]["frame_id"], 1)
        self.assertEqual(new_fp[0]["cell_ids"], ["cell_1"])
        self.assertEqual(new_fp[0]["component_ids"], ["component_001"])
        self.assertEqual(new_fp[0]["rule_ids"], ["R_FP_1"])
        self.assertEqual(new_fp[0]["top_rule_id"], "R_FP_1")
        self.assertEqual(resolved_fn[0]["frame_id"], 3)
        self.assertIn("f1_delta", analysis["tradeoff"])
        self.assertIn("average_precision_delta", analysis["tradeoff"])
        self.assertEqual(analysis["new_false_positive_groups"]["by_video"][0], {"value": "v1", "count": 2})
        self.assertEqual(analysis["new_false_positive_groups"]["by_rule"][0], {"value": "R_FP_1", "count": 1})
        self.assertTrue(analysis_json_exists)
        self.assertTrue(analysis_rows_exists)
        self.assertTrue(analysis_summary_exists)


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
    explanations_by_frame: dict[int, list[dict[str, Any]]] | None = None,
) -> Path:
    result_dir = root / "results" / name
    result_dir.mkdir(parents=True)
    model_dir = root / "models" / name
    model_dir.mkdir(parents=True)
    explanations_by_frame = explanations_by_frame or {}
    rows = [
        {
            "dataset": "unit_dataset",
            "split": "test",
            "video_id": "v1",
            "frame_id": str(index),
            "frame_score": f"{score:.8f}",
            "smoothed_frame_score": f"{score:.8f}",
            "severity": "high" if score >= 0.90 else "medium" if score >= 0.70 else "none",
            "top_cells": json.dumps([f"cell_{index}"], ensure_ascii=False),
            "explanation_contributions": json.dumps(explanations_by_frame.get(index, []), ensure_ascii=False),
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
                "threshold_source": "config",
                "configured_no_validation_mode": False,
                "effective_no_validation_mode": False,
                "calibration_split": {"split_method": "video", "calibration_rows_loaded": 2},
                "dynamic_k": {"enabled_cells": 0},
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return result_dir


def _rule_explanation(cell_id: str, component_id: str, rule_id: str, score: float) -> dict[str, Any]:
    return {
        "schema_version": "spec_9.explanation.v1",
        "explanation_rank": 1,
        "contribution_type": "rule",
        "score_name": "rule_contribution_score",
        "contribution_score": score,
        "reason": f"rule {rule_id} raised the frame score",
        "cell_id": cell_id,
        "component_id": component_id,
        "rule_id": rule_id,
    }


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
            "fp_analysis_drop_threshold": 0.05,
        },
    }


if __name__ == "__main__":
    unittest.main()
