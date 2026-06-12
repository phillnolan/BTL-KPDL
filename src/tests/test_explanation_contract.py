from __future__ import annotations

import csv
import json
import tempfile
import unittest
from pathlib import Path

from kpdl_anomaly.alerts import build_alerts
from kpdl_anomaly.evaluation import _read_frame_scores
from kpdl_anomaly.schema import FRAME_SCORE_COLUMNS
from kpdl_anomaly.scoring import _frame_records


class ExplanationContractTest(unittest.TestCase):
    def test_frame_alert_and_evaluation_share_explanation_contract(self) -> None:
        entries = [
            _entry(
                "0",
                row="0",
                col="0",
                score=0.90,
                rule_contributions=[
                    {
                        "rule_id": "R1",
                        "antecedent": ["cell=0"],
                        "consequent": ["cluster=C2"],
                        "missing": ["cluster=C2"],
                        "support": 0.30,
                        "confidence": 0.95,
                        "lift": 1.5,
                        "weight_by": "confidence",
                        "contribution_score": 0.95,
                        "reason": "rule R1 expected cluster=C2",
                    }
                ],
            ),
            _entry("1", row="0", col="1", score=0.70),
        ]
        frame = _frame_records({("unit_dataset", "test", "v1", 5): entries})[0]

        explanations = frame["explanation_contributions"]
        types = {item["contribution_type"] for item in explanations}
        self.assertEqual(types, {"distance", "component", "rule"})
        self.assertTrue(all(value is not None for item in explanations for value in item.values()))

        distance = next(item for item in explanations if item["contribution_type"] == "distance")
        self.assertEqual(distance["score_name"], "cluster_distance_score")
        self.assertEqual(distance["cell_id"], "0")
        self.assertIn("cluster_threshold", distance)
        self.assertIn("nearest_cluster", distance)

        component = next(item for item in explanations if item["contribution_type"] == "component")
        self.assertEqual(component["component_id"], "component_001")
        self.assertEqual(component["component_cells"], ["0", "1"])
        self.assertEqual(component["component_area"], 2)

        rule = next(item for item in explanations if item["contribution_type"] == "rule")
        self.assertEqual(rule["rule_id"], "R1")
        self.assertEqual(rule["antecedent"], ["cell=0"])
        self.assertEqual(rule["consequent"], ["cluster=C2"])
        self.assertAlmostEqual(rule["confidence"], 0.95)

        frame["smoothed_frame_score"] = 0.95
        frame["severity"] = "high"
        alerts = build_alerts("unit_dataset", {"v1": [frame]}, min_consecutive=1)
        self.assertEqual(alerts[0]["explanation_contributions"], explanations)
        self.assertTrue(any("rule R1" in reason for reason in alerts[0]["reasons"]))

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "frame_scores.csv"
            _write_frame_scores(path, frame)
            rows, warnings = _read_frame_scores(path, ["frame_score", "smoothed_frame_score"])

        self.assertEqual(warnings, [])
        self.assertEqual(rows[0].explanation_contributions[0]["schema_version"], "spec_9.explanation.v1")
        self.assertEqual(
            {item["contribution_type"] for item in rows[0].explanation_contributions},
            {"distance", "component", "rule"},
        )


def _entry(
    cell_id: str,
    row: str,
    col: str,
    score: float,
    rule_contributions: list[dict[str, object]] | None = None,
) -> dict[str, object]:
    return {
        "cell_id": cell_id,
        "cell_row": row,
        "cell_col": col,
        "cell_score": score,
        "cluster_distance": score,
        "cluster_threshold": 1.0,
        "cluster_distance_score": score,
        "temporal_change_score": 0.0,
        "nearest_cluster": 0,
        "rare_token_score": 0.0,
        "rule_violation_score": 0.0,
        "rule_contributions": rule_contributions or [],
        "token_rule_reasons": [],
        "selection_source": "score_threshold",
        "selection_threshold": 0.25,
        "selection_top_k": 2,
    }


def _write_frame_scores(path: Path, frame: dict[str, object]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FRAME_SCORE_COLUMNS)
        writer.writeheader()
        writer.writerow(
            {
                "dataset": frame["dataset"],
                "split": frame["split"],
                "video_id": frame["video_id"],
                "frame_id": frame["frame_id"],
                "frame_score": frame["frame_score"],
                "component_score": frame["component_score"],
                "smoothed_frame_score": frame["smoothed_frame_score"],
                "severity": frame["severity"],
                "top_cells": json.dumps(frame["top_cells"], ensure_ascii=False),
                "components": json.dumps(frame["components"], ensure_ascii=False),
                "cell_contributions": json.dumps(frame["cell_contributions"], ensure_ascii=False),
                "explanation_contributions": json.dumps(frame["explanation_contributions"], ensure_ascii=False),
            }
        )


if __name__ == "__main__":
    unittest.main()
