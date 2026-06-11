from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import yaml

from kpdl_anomaly.config import load_anomaly_config
from kpdl_anomaly.rule_scoring import RuleScorer
from kpdl_anomaly.scoring import _rule_output_columns


class WeightedRuleScoringTest(unittest.TestCase):
    def test_high_confidence_rule_contributes_more_than_low_confidence_rule(self) -> None:
        scorer = _scorer(
            weight_by="confidence",
            rules=[
                _rule("R_LOW", consequent=["cluster=C1"], support=0.40, confidence=0.65, lift=1.5),
                _rule("R_HIGH", consequent=["cluster=C2"], support=0.30, confidence=0.95, lift=1.1),
            ],
        )

        score = scorer.score(_row(), nearest_cluster=0)

        self.assertEqual(score.violated_rules, ["R_HIGH", "R_LOW"])
        self.assertAlmostEqual(score.rule_violation_score, 0.95)
        self.assertGreater(
            score.rule_contributions[0]["contribution_score"],
            score.rule_contributions[1]["contribution_score"],
        )
        top = score.rule_contributions[0]
        self.assertEqual(top["rule_id"], "R_HIGH")
        self.assertEqual(top["antecedent"], ["cell=0"])
        self.assertEqual(top["consequent"], ["cluster=C2"])
        self.assertEqual(top["missing"], ["cluster=C2"])
        self.assertEqual(top["weight_by"], "confidence")
        self.assertIn("support", top)
        self.assertIn("confidence", top)
        self.assertIn("lift", top)
        self.assertIn("contribution_score", top)
        self.assertIn("confidence=0.9500", top["reason"])
        output_columns = _rule_output_columns(score)
        output_contributions = json.loads(output_columns["rule_contributions"])
        self.assertEqual(output_contributions[0]["rule_id"], "R_HIGH")
        self.assertIn("contribution_score", output_contributions[0])

    def test_rule_below_min_confidence_does_not_contribute(self) -> None:
        scorer = _scorer(
            weight_by="confidence",
            min_confidence=0.60,
            rules=[_rule("R_WEAK", consequent=["cluster=C1"], support=0.40, confidence=0.40, lift=2.0)],
        )

        score = scorer.score(_row(), nearest_cluster=0)

        self.assertEqual(score.rule_violation_score, 0.0)
        self.assertEqual(score.violated_rules, [])
        self.assertEqual(score.rule_contributions, [])

    def test_rule_below_min_support_does_not_contribute(self) -> None:
        scorer = _scorer(
            weight_by="confidence",
            min_support=0.20,
            rules=[_rule("R_RARE", consequent=["cluster=C1"], support=0.10, confidence=0.95, lift=2.0)],
        )

        score = scorer.score(_row(), nearest_cluster=0)

        self.assertEqual(score.rule_violation_score, 0.0)
        self.assertEqual(score.violated_rules, [])
        self.assertEqual(score.rule_contributions, [])

    def test_support_and_lift_weight_modes_change_contribution_order(self) -> None:
        support_scorer = _scorer(
            weight_by="support",
            rules=[
                _rule("R_SUPPORT_HIGH", consequent=["cluster=C1"], support=0.80, confidence=0.90, lift=1.1),
                _rule("R_SUPPORT_LOW", consequent=["cluster=C2"], support=0.20, confidence=0.90, lift=2.0),
            ],
        )
        lift_scorer = _scorer(
            weight_by="lift",
            rules=[
                _rule("R_LIFT_LOW", consequent=["cluster=C1"], support=0.80, confidence=0.90, lift=1.0),
                _rule("R_LIFT_HIGH", consequent=["cluster=C2"], support=0.20, confidence=0.90, lift=2.0),
            ],
        )

        support_score = support_scorer.score(_row(), nearest_cluster=0)
        lift_score = lift_scorer.score(_row(), nearest_cluster=0)

        self.assertEqual(support_score.violated_rules[0], "R_SUPPORT_HIGH")
        self.assertEqual(lift_score.violated_rules[0], "R_LIFT_HIGH")
        self.assertAlmostEqual(support_score.rule_contributions[0]["contribution_score"], 0.72)
        self.assertAlmostEqual(lift_score.rule_contributions[0]["contribution_score"], 0.90)

    def test_invalid_manifest_weight_mode_falls_back_to_config(self) -> None:
        scorer = _scorer(
            weight_by="support",
            manifest_weight_by="unexpected",
            rules=[_rule("R_SUPPORT", consequent=["cluster=C1"], support=0.50, confidence=0.90, lift=2.0)],
        )

        score = scorer.score(_row(), nearest_cluster=0)

        self.assertEqual(score.rule_contributions[0]["weight_by"], "support")
        self.assertAlmostEqual(score.rule_contributions[0]["contribution_score"], 0.45)


def _scorer(
    weight_by: str,
    rules: list[dict[str, object]],
    min_support: float = 0.01,
    min_confidence: float = 0.60,
    manifest_weight_by: str | None = None,
) -> RuleScorer:
    config = load_anomaly_config(_write_config(weight_by=weight_by, min_confidence=min_confidence), project_root=Path.cwd())
    manifest = {
        "dataset": "unit_dataset",
        "feature_columns": ["x", "y"],
        "min_support": min_support,
        "min_confidence": min_confidence,
        "min_lift": 1.0,
        "weight_by": manifest_weight_by or weight_by,
        "token_schema": {
            "include_cell_token": True,
            "include_cluster_token": True,
            "include_brightness_token": False,
            "include_direction_token": False,
        },
    }
    return RuleScorer(
        rule_dir=Path.cwd(),
        manifest=manifest,
        token_bins={"features": {}},
        itemsets=[],
        rules=rules,
        config=config,
    )


def _rule(
    rule_id: str,
    consequent: list[str],
    support: float,
    confidence: float,
    lift: float,
) -> dict[str, object]:
    return {
        "rule_id": rule_id,
        "antecedent": ["cell=0"],
        "consequent": consequent,
        "support": support,
        "confidence": confidence,
        "lift": lift,
    }


def _row() -> dict[str, str]:
    return {
        "cell_id": "0",
        "cell_row": "0",
        "cell_col": "0",
        "x": "0.0",
        "y": "0.0",
    }


def _write_config(weight_by: str, min_confidence: float) -> Path:
    directory = tempfile.TemporaryDirectory()
    path = Path(directory.name) / "config.yaml"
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
        "model": {"clusters_per_cell": 1},
        "scoring": {"feature_columns": ["x", "y"]},
        "rules": {
            "enabled": True,
            "min_confidence": min_confidence,
            "min_lift": 1.0,
            "weight_by": weight_by,
        },
    }
    path.write_text(yaml.safe_dump(raw, sort_keys=False), encoding="utf-8")
    _TEMP_DIRS.append(directory)
    return path


_TEMP_DIRS: list[tempfile.TemporaryDirectory[str]] = []


if __name__ == "__main__":
    unittest.main()
