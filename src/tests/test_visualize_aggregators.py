from __future__ import annotations

from pathlib import Path

from kpdl_visualize.aggregators import (
    aggregate_by_video,
    aggregate_cells,
    confusion_at_threshold,
    count_by_value,
    score_distribution_by_label,
    top_n_rows,
)


def test_aggregate_cells_computes_mean_max_count() -> None:
    rows = [
        {"cell_id": "00_01", "cell_row": "0", "cell_col": "1", "cell_score": "0.5"},
        {"cell_id": "00_01", "cell_row": "0", "cell_col": "1", "cell_score": "0.7"},
        {"cell_id": "00_02", "cell_row": "0", "cell_col": "2", "cell_score": "0.2"},
    ]

    aggregates = aggregate_cells(rows, value_column="cell_score")

    assert aggregates[0].cell_id == "00_01"
    assert aggregates[0].count == 2
    assert aggregates[0].mean == 0.6
    assert aggregates[0].max == 0.7


def test_top_n_rows_keeps_only_highest_scores() -> None:
    rows = [{"frame_id": str(index), "score": str(score)} for index, score in enumerate([0.1, 0.9, 0.4])]

    top = top_n_rows(rows, score_column="score", n=2)

    assert [row["frame_id"] for row in top] == ["1", "2"]


def test_video_and_label_aggregates() -> None:
    rows = [
        {"video_id": "A", "score": "0.1", "label": "0", "severity": "none"},
        {"video_id": "A", "score": "0.9", "label": "1", "severity": "high"},
        {"video_id": "B", "score": "0.5", "label": "1", "severity": "medium"},
    ]

    by_video = aggregate_by_video(rows, value_column="score")
    by_label = score_distribution_by_label(rows, score_column="score")
    severity = count_by_value(rows, "severity")

    assert by_video["A"].count == 2
    assert by_video["A"].max == 0.9
    assert by_label[1].mean == 0.7
    assert severity == {"none": 1, "high": 1, "medium": 1}


def test_confusion_at_threshold() -> None:
    rows = [
        {"label": "1", "score": "0.8"},
        {"label": "1", "score": "0.2"},
        {"label": "0", "score": "0.7"},
        {"label": "0", "score": "0.1"},
    ]

    confusion = confusion_at_threshold(rows, score_column="score", threshold=0.5)

    assert confusion.tp == 1
    assert confusion.fp == 1
    assert confusion.tn == 1
    assert confusion.fn == 1
    assert confusion.precision == 0.5
    assert confusion.recall == 0.5


def test_aggregators_do_not_import_matplotlib() -> None:
    source = Path("kpdl_visualize/aggregators.py").read_text(encoding="utf-8")

    assert "matplotlib" not in source
