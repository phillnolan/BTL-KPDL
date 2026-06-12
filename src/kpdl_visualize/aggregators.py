from __future__ import annotations

import heapq
from collections import Counter, defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

from .schema import CellAggregate, ConfusionCounts, NumericSummary


@dataclass
class _RunningStats:
    count: int = 0
    total: float = 0.0
    max_value: float | None = None
    min_value: float | None = None
    row: int | None = None
    col: int | None = None

    def add(self, value: float, *, row: int | None = None, col: int | None = None) -> None:
        self.count += 1
        self.total += value
        self.max_value = value if self.max_value is None else max(self.max_value, value)
        self.min_value = value if self.min_value is None else min(self.min_value, value)
        self.row = self.row if self.row is not None else row
        self.col = self.col if self.col is not None else col

    def numeric_summary(self) -> NumericSummary:
        if self.count == 0 or self.max_value is None or self.min_value is None:
            return NumericSummary(count=0, mean=0.0, max=0.0, min=0.0)
        return NumericSummary(
            count=self.count,
            mean=self.total / self.count,
            max=self.max_value,
            min=self.min_value,
        )


def count_by_value(rows: Iterable[dict[str, Any]], column: str) -> dict[str, int]:
    counts: Counter[str] = Counter()
    for row in rows:
        counts[str(row.get(column, ""))] += 1
    return dict(counts)


def numeric_summary(rows: Iterable[dict[str, Any]], value_column: str) -> NumericSummary:
    stats = _RunningStats()
    for row in rows:
        value = to_float(row.get(value_column))
        if value is not None:
            stats.add(value)
    return stats.numeric_summary()


def aggregate_cells(
    rows: Iterable[dict[str, Any]],
    *,
    value_column: str,
    cell_column: str = "cell_id",
    row_column: str = "cell_row",
    col_column: str = "cell_col",
) -> list[CellAggregate]:
    by_cell: dict[str, _RunningStats] = defaultdict(_RunningStats)
    for row in rows:
        cell_id = str(row.get(cell_column, ""))
        if not cell_id:
            continue
        value = to_float(row.get(value_column))
        if value is None:
            continue
        by_cell[cell_id].add(
            value,
            row=to_int(row.get(row_column)),
            col=to_int(row.get(col_column)),
        )
    aggregates = [
        CellAggregate(
            cell_id=cell_id,
            row=stats.row,
            col=stats.col,
            count=stats.count,
            mean=stats.total / stats.count if stats.count else 0.0,
            max=stats.max_value if stats.max_value is not None else 0.0,
        )
        for cell_id, stats in by_cell.items()
    ]
    return sorted(aggregates, key=lambda item: item.cell_id)


def aggregate_by_video(rows: Iterable[dict[str, Any]], *, value_column: str) -> dict[str, NumericSummary]:
    by_video: dict[str, _RunningStats] = defaultdict(_RunningStats)
    for row in rows:
        video_id = str(row.get("video_id", ""))
        value = to_float(row.get(value_column))
        if video_id and value is not None:
            by_video[video_id].add(value)
    return {video_id: stats.numeric_summary() for video_id, stats in sorted(by_video.items())}


def top_n_rows(
    rows: Iterable[dict[str, Any]],
    *,
    score_column: str,
    n: int,
) -> list[dict[str, Any]]:
    if n <= 0:
        return []
    heap: list[tuple[float, int, dict[str, Any]]] = []
    for index, row in enumerate(rows):
        score = to_float(row.get(score_column))
        if score is None:
            continue
        item = (score, index, row)
        if len(heap) < n:
            heapq.heappush(heap, item)
        elif score > heap[0][0]:
            heapq.heapreplace(heap, item)
    return [row for score, index, row in sorted(heap, key=lambda item: (-item[0], item[1]))]


def score_distribution_by_label(
    rows: Iterable[dict[str, Any]],
    *,
    score_column: str,
    label_column: str = "label",
) -> dict[int, NumericSummary]:
    by_label: dict[int, _RunningStats] = defaultdict(_RunningStats)
    for row in rows:
        label = to_int(row.get(label_column))
        score = to_float(row.get(score_column))
        if label is None or score is None:
            continue
        by_label[1 if label else 0].add(score)
    return {label: stats.numeric_summary() for label, stats in sorted(by_label.items())}


def confusion_at_threshold(
    rows: Iterable[dict[str, Any]],
    *,
    score_column: str,
    threshold: float,
    label_column: str = "label",
) -> ConfusionCounts:
    tp = fp = tn = fn = 0
    for row in rows:
        label = to_int(row.get(label_column))
        score = to_float(row.get(score_column))
        if label is None or score is None:
            continue
        predicted = score >= threshold
        actual = bool(label)
        if predicted and actual:
            tp += 1
        elif predicted and not actual:
            fp += 1
        elif not predicted and actual:
            fn += 1
        else:
            tn += 1
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2.0 * precision * recall / (precision + recall) if precision + recall else 0.0
    return ConfusionCounts(
        threshold=float(threshold),
        tp=tp,
        fp=fp,
        tn=tn,
        fn=fn,
        precision=float(precision),
        recall=float(recall),
        f1=float(f1),
    )


def top_nested_items(
    rows: Iterable[dict[str, Any]],
    *,
    field: str,
    key: str,
    n: int,
) -> list[tuple[str, int]]:
    counts: Counter[str] = Counter()
    for row in rows:
        values = row.get(field)
        if not isinstance(values, list):
            continue
        for item in values:
            if isinstance(item, dict):
                value = item.get(key)
            else:
                value = item
            if value not in (None, ""):
                counts[str(value)] += 1
    return counts.most_common(n)


def to_float(value: Any) -> float | None:
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def to_int(value: Any) -> int | None:
    if value in (None, ""):
        return None
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return None
