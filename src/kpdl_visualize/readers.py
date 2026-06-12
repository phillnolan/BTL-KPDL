from __future__ import annotations

import csv
import json
from collections.abc import Iterator, Sequence
from pathlib import Path
from typing import Any

DEFAULT_JSON_FIELDS: tuple[str, ...] = (
    "top_cells",
    "components",
    "cell_contributions",
    "explanation_contributions",
    "tokens",
    "rare_itemset",
    "violated_rules",
    "rule_contributions",
    "token_rule_reasons",
)

FEATURE_COLUMNS: tuple[str, ...] = (
    "dataset",
    "split",
    "video_id",
    "cube_id",
    "center_frame_id",
    "cell_id",
    "cell_row",
    "cell_col",
)

FRAME_SCORE_COLUMNS: tuple[str, ...] = (
    "dataset",
    "split",
    "video_id",
    "frame_id",
    "frame_score",
)

CELL_SCORE_COLUMNS: tuple[str, ...] = (
    "dataset",
    "split",
    "video_id",
    "cube_id",
    "cell_id",
    "cell_score",
)

FRAME_LABEL_COLUMNS: tuple[str, ...] = (
    "dataset",
    "split",
    "video_id",
    "frame_id",
    "label",
)


class ArtifactReadError(ValueError):
    """Raised when a pipeline artifact has an unexpected read contract."""


def read_json(path: str | Path, *, missing_ok: bool = False) -> Any:
    json_path = Path(path)
    if not json_path.exists():
        if missing_ok:
            return None
        raise FileNotFoundError(json_path)
    with json_path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def iter_csv_rows(
    path: str | Path,
    *,
    required_columns: Sequence[str] = (),
    json_fields: Sequence[str] = DEFAULT_JSON_FIELDS,
) -> Iterator[dict[str, Any]]:
    csv_path = Path(path)
    if not csv_path.exists():
        raise FileNotFoundError(csv_path)
    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        _require_columns(csv_path, reader.fieldnames, required_columns)
        for row in reader:
            yield _parse_json_fields(row, json_fields)


def iter_feature_rows(path: str | Path) -> Iterator[dict[str, Any]]:
    return iter_csv_rows(path, required_columns=FEATURE_COLUMNS)


def iter_frame_scores(path: str | Path) -> Iterator[dict[str, Any]]:
    return iter_csv_rows(path, required_columns=FRAME_SCORE_COLUMNS)


def iter_cell_scores(path: str | Path) -> Iterator[dict[str, Any]]:
    return iter_csv_rows(path, required_columns=CELL_SCORE_COLUMNS)


def iter_frame_labels(path: str | Path, *, score_columns: Sequence[str] = ()) -> Iterator[dict[str, Any]]:
    required = tuple(FRAME_LABEL_COLUMNS) + tuple(score_columns)
    return iter_csv_rows(path, required_columns=required)


def csv_header(path: str | Path) -> list[str]:
    csv_path = Path(path)
    if not csv_path.exists():
        raise FileNotFoundError(csv_path)
    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.reader(handle)
        try:
            return next(reader)
        except StopIteration:
            return []


def parse_json_field(value: Any, *, default: Any = None) -> Any:
    if value in (None, ""):
        return [] if default is None else default
    if isinstance(value, (list, dict)):
        return value
    if not isinstance(value, str):
        return value
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return value


def _parse_json_fields(row: dict[str, str], json_fields: Sequence[str]) -> dict[str, Any]:
    parsed: dict[str, Any] = dict(row)
    for field in json_fields:
        if field in parsed:
            parsed[field] = parse_json_field(parsed[field])
    return parsed


def _require_columns(path: Path, fieldnames: Sequence[str] | None, required_columns: Sequence[str]) -> None:
    available = set(fieldnames or ())
    missing = [column for column in required_columns if column not in available]
    if missing:
        missing_text = ", ".join(missing)
        raise ArtifactReadError(f"{path} is missing required column(s): {missing_text}")
