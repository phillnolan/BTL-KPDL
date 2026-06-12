from __future__ import annotations

from typing import Any

import numpy as np

from .figures import FigureSession
from .schema import CellAggregate


def add_split_stats_figure(session: FigureSession, *, dataset: str, stats: dict[str, Any]) -> None:
    splits = stats.get("splits", {}) if isinstance(stats, dict) else {}
    if not splits:
        session.add_warning("preprocess: preprocess_stats.json has no splits section.")
        return
    metrics = ("num_videos", "num_frames", "num_cubes", "num_feature_rows")
    labels = list(splits)
    result = session.new_figure(title=f"{dataset} preprocess split stats", stage="preprocess")
    if result is None:
        return
    figure, axes = result
    x = np.arange(len(labels))
    width = 0.18
    for offset, metric in enumerate(metrics):
        values = [float(splits[label].get(metric, 0.0)) for label in labels]
        axes.bar(x + (offset - 1.5) * width, values, width=width, label=metric)
    axes.set_xticks(x)
    axes.set_xticklabels(labels)
    axes.set_ylabel("count")
    axes.legend(fontsize=8)
    axes.grid(axis="y", alpha=0.25)
    figure.tight_layout()


def add_grid_overview_figure(session: FigureSession, *, dataset: str, grid: dict[str, Any]) -> None:
    rows = int(grid.get("rows", 0) or 0)
    cols = int(grid.get("cols", 0) or 0)
    if rows <= 0 or cols <= 0:
        session.add_warning("preprocess: grid.json has invalid rows/cols.")
        return
    result = session.new_figure(title=f"{dataset} grid overview ({rows}x{cols})", stage="preprocess")
    if result is None:
        return
    figure, axes = result
    data = np.ones((rows, cols), dtype=float)
    axes.imshow(data, cmap="Greys", vmin=0.0, vmax=1.0)
    axes.set_xticks(np.arange(-0.5, cols, 1), minor=True)
    axes.set_yticks(np.arange(-0.5, rows, 1), minor=True)
    axes.grid(which="minor", color="black", linewidth=0.4)
    axes.tick_params(which="both", bottom=False, left=False, labelbottom=False, labelleft=False)
    axes.set_xlabel(f"{grid.get('resized_width', '?')} px wide")
    axes.set_ylabel(f"{grid.get('resized_height', '?')} px high")
    figure.tight_layout()


def add_cell_heatmap_figure(
    session: FigureSession,
    *,
    dataset: str,
    grid: dict[str, Any],
    cells: list[CellAggregate],
    title: str,
    metric_label: str,
) -> None:
    rows = int(grid.get("rows", 0) or 0)
    cols = int(grid.get("cols", 0) or 0)
    if rows <= 0 or cols <= 0 or not cells:
        session.add_warning(f"preprocess: no cell values available for {metric_label}.")
        return
    data = np.full((rows, cols), np.nan, dtype=float)
    for cell in cells:
        row = cell.row if cell.row is not None else _cell_part(cell.cell_id, 0)
        col = cell.col if cell.col is not None else _cell_part(cell.cell_id, 1)
        if row is not None and col is not None and 0 <= row < rows and 0 <= col < cols:
            data[row, col] = cell.mean
    result = session.new_figure(title=f"{dataset} {title}", stage="preprocess")
    if result is None:
        return
    figure, axes = result
    image = axes.imshow(data, cmap="viridis")
    axes.set_xlabel("cell col")
    axes.set_ylabel("cell row")
    figure.colorbar(image, ax=axes, label=metric_label)
    figure.tight_layout()


def _cell_part(cell_id: str, index: int) -> int | None:
    parts = cell_id.split("_")
    if len(parts) <= index:
        return None
    try:
        return int(parts[index])
    except ValueError:
        return None
