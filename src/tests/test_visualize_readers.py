from __future__ import annotations

import csv
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from kpdl_visualize.readers import ArtifactReadError, iter_frame_scores, parse_json_field, read_json


def test_iter_frame_scores_streams_and_parses_json_fields() -> None:
    with _temp_project() as root:
        path = root / "frame_scores.csv"
        _write_csv(
            path,
            ["dataset", "split", "video_id", "frame_id", "frame_score", "top_cells", "components"],
            [
                {
                    "dataset": "demo",
                    "split": "test",
                    "video_id": "Test001",
                    "frame_id": "1",
                    "frame_score": "0.9",
                    "top_cells": '["00_01", "00_02"]',
                    "components": '[{"component_id": "c1", "score": 0.9}]',
                }
            ],
        )

        rows = iter_frame_scores(path)

        assert not isinstance(rows, list)
        row = next(rows)
        rows.close()
        assert row["top_cells"] == ["00_01", "00_02"]
        assert row["components"][0]["component_id"] == "c1"


def test_iter_csv_rows_reports_missing_columns() -> None:
    with _temp_project() as root:
        path = root / "frame_scores.csv"
        _write_csv(path, ["dataset", "split", "video_id", "frame_id"], [])

        with pytest.raises(ArtifactReadError):
            next(iter_frame_scores(path))


def test_read_json_missing_ok() -> None:
    with _temp_project() as root:
        assert read_json(root / "missing.json", missing_ok=True) is None


def test_parse_json_field_falls_back_to_original_text() -> None:
    assert parse_json_field("not-json") == "not-json"


def test_readers_do_not_import_matplotlib() -> None:
    source = Path("kpdl_visualize/readers.py").read_text(encoding="utf-8")

    assert "matplotlib" not in source


def _write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


@contextmanager
def _temp_project() -> Iterator[Path]:
    with TemporaryDirectory(dir=Path.cwd()) as directory:
        yield Path(directory)
