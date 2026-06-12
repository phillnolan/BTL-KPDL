from __future__ import annotations

from collections import Counter
from typing import Any

import numpy as np

from .figures import FigureSession
from .schema import CellAggregate


def add_timeline_figure(
    session: FigureSession,
    *,
    dataset: str,
    timeline: dict[str, object],
    score_column: str,
) -> None:
    frame_ids = timeline.get("frame_ids", [])
    scores = timeline.get("scores", [])
    video_id = timeline.get("video_id") or "unknown"
    if not frame_ids or not scores:
        session.add_warning(f"test: no frame timeline rows for score column {score_column}.")
        return
    result = session.new_figure(title=f"{dataset} {video_id} {score_column} timeline", stage="test")
    if result is None:
        return
    figure, axes = result
    axes.plot(frame_ids, scores, linewidth=1.4)
    axes.set_xlabel("frame")
    axes.set_ylabel(score_column)
    axes.grid(alpha=0.25)
    figure.tight_layout()


def add_severity_count_figure(session: FigureSession, *, dataset: str, scoring_stats: dict[str, Any]) -> None:
    counts = scoring_stats.get("severity_counts", {}) if isinstance(scoring_stats, dict) else {}
    if not counts:
        session.add_warning("test: scoring_stats.json has no severity_counts.")
        return
    labels = list(counts)
    result = session.new_figure(title=f"{dataset} severity counts", stage="test")
    if result is None:
        return
    figure, axes = result
    axes.bar(labels, [counts[label] for label in labels], color=["#2f7d5b", "#9b5a16", "#a33a3a"][: len(labels)])
    axes.set_ylabel("frames")
    axes.grid(axis="y", alpha=0.25)
    figure.tight_layout()


def add_top_cells_figure(
    session: FigureSession,
    *,
    dataset: str,
    top_rows: list[dict[str, object]],
    score_column: str,
) -> None:
    counts: Counter[str] = Counter()
    for row in top_rows:
        top_cells = row.get("top_cells")
        if isinstance(top_cells, list):
            counts.update(str(cell) for cell in top_cells)
    if not counts:
        session.add_warning("test: frame_scores.csv has no top_cells data.")
        return
    labels, values = zip(*counts.most_common(10))
    result = session.new_figure(title=f"{dataset} top cells in highest {score_column} frames", stage="test")
    if result is None:
        return
    figure, axes = result
    axes.barh(labels, values, color="#175e8f")
    axes.invert_yaxis()
    axes.set_xlabel("count in top frames")
    axes.grid(axis="x", alpha=0.25)
    figure.tight_layout()


def add_cell_score_heatmap_figure(session: FigureSession, *, dataset: str, cells: list[CellAggregate]) -> None:
    values = [
        (cell.row, cell.col, cell.mean)
        for cell in cells
        if cell.row is not None and cell.col is not None
    ]
    if not values:
        session.add_warning("test: no cell score aggregate values available.")
        return
    rows = max(row for row, _, _ in values) + 1
    cols = max(col for _, col, _ in values) + 1
    data = np.full((rows, cols), np.nan, dtype=float)
    for row, col, value in values:
        data[row, col] = value
    result = session.new_figure(title=f"{dataset} mean cell score heatmap", stage="test")
    if result is None:
        return
    figure, axes = result
    image = axes.imshow(data, cmap="inferno")
    axes.set_xlabel("cell col")
    axes.set_ylabel("cell row")
    figure.colorbar(image, ax=axes, label="mean cell score")
    figure.tight_layout()
