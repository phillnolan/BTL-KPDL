from __future__ import annotations

import unittest

from kpdl_anomaly.scoring import _connected_components, _frame_records


class ConnectedComponentsTest(unittest.TestCase):
    def test_adjacent_cells_are_grouped_and_drive_frame_score(self) -> None:
        entries = [
            _entry("0", row="0", col="0", score=0.90),
            _entry("1", row="0", col="1", score=0.70),
            _entry("8", row="2", col="2", score=0.40),
        ]

        components = _connected_components(entries)

        self.assertEqual(len(components), 2)
        self.assertEqual(components[0]["component_id"], "component_001")
        self.assertEqual(set(components[0]["cells"]), {"0", "1"})
        self.assertEqual(components[0]["area"], 2)
        self.assertEqual(components[0]["bbox"], {"min_row": 0, "max_row": 0, "min_col": 0, "max_col": 1})
        self.assertAlmostEqual(components[0]["score"], 0.80)
        self.assertEqual(entries[0]["component_id"], "component_001")
        self.assertEqual(entries[1]["component_id"], "component_001")

        records = _frame_records({("unit_dataset", "test", "v1", 5): entries})
        frame = records[0]
        self.assertAlmostEqual(frame["component_score"], 0.80)
        self.assertAlmostEqual(frame["frame_score"], 0.80)
        self.assertEqual(frame["components"][0]["component_id"], "component_001")
        self.assertEqual(frame["cell_contributions"][0]["component_id"], "component_001")

    def test_missing_row_or_col_falls_back_to_singleton_component(self) -> None:
        entries = [
            _entry("missing", row="", col="", score=0.65),
            _entry("valid", row="1", col="1", score=0.60),
        ]

        components = _connected_components(entries)

        missing = next(component for component in components if component["cells"] == ["missing"])
        self.assertEqual(missing["status"], "missing_grid_position")
        self.assertEqual(missing["area"], 1)
        self.assertIsNone(missing["bbox"])
        self.assertEqual(entries[0]["component_status"], "missing_grid_position")


def _entry(cell_id: str, row: str, col: str, score: float) -> dict[str, object]:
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
        "token_rule_reasons": [],
        "selection_source": "score_threshold",
        "selection_threshold": 0.25,
        "selection_top_k": 2,
    }


if __name__ == "__main__":
    unittest.main()
