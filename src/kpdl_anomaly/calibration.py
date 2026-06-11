from __future__ import annotations

import csv
import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from kpdl_preprocess.config import ConfigError, get_nested

from .feature_selection import row_to_vector
from .io import validate_feature_header
from .schema import METADATA_COLUMNS


@dataclass(frozen=True)
class CalibrationSettings:
    enabled: bool
    fraction: float
    min_train_core_rows: int
    min_calibration_rows: int
    prefer: str


@dataclass(frozen=True)
class CalibrationRecord:
    cell_id: str
    vector: list[float]
    video_id: str
    time_index: int | None


@dataclass(frozen=True)
class CalibrationSplitResult:
    train_core_by_cell: dict[str, list[list[float]]]
    calibration_by_cell: dict[str, list[list[float]]]
    header: list[str]
    rows_read: int
    rows_loaded: int
    train_core_rows_loaded: int
    calibration_rows_loaded: int
    invalid_rows: int
    split_mismatches: int
    enabled: bool
    no_validation_mode: bool
    split_method: str
    reason: str
    threshold_source: str
    metadata: dict[str, Any]


def resolve_calibration_settings(raw_config: dict[str, Any], preset: str) -> CalibrationSettings:
    section = raw_config.get("calibration", {})
    if section is None:
        section = {}
    if not isinstance(section, dict):
        raise ConfigError("calibration must be a mapping")

    configured_no_validation = bool(raw_config.get("no_validation_mode", False))
    enabled_default = preset == "improved"
    enabled = False if configured_no_validation else bool(get_nested(raw_config, "calibration", "enabled", default=enabled_default))
    fraction = float(get_nested(raw_config, "calibration", "fraction", default=0.20))
    if not 0.0 < fraction < 1.0:
        raise ConfigError("calibration.fraction must be in the interval (0, 1)")

    min_train_core_rows = int(get_nested(raw_config, "calibration", "min_train_core_rows", default=1))
    min_calibration_rows = int(get_nested(raw_config, "calibration", "min_calibration_rows", default=1))
    if min_train_core_rows <= 0 or min_calibration_rows <= 0:
        raise ConfigError("calibration min row settings must be positive")

    prefer = str(get_nested(raw_config, "calibration", "prefer", default="video")).lower()
    if prefer not in {"video", "time"}:
        raise ConfigError("calibration.prefer must be one of: video, time")

    return CalibrationSettings(
        enabled=enabled,
        fraction=fraction,
        min_train_core_rows=min_train_core_rows,
        min_calibration_rows=min_calibration_rows,
        prefer=prefer,
    )


def split_train_features(
    feature_path: str | Path,
    feature_columns: list[str],
    settings: CalibrationSettings,
) -> CalibrationSplitResult:
    header = validate_feature_header(feature_path, METADATA_COLUMNS + feature_columns)
    records: list[CalibrationRecord] = []
    rows_read = 0
    invalid_rows = 0
    split_mismatches = 0

    with Path(feature_path).open("r", newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            rows_read += 1
            if row.get("split") != "train":
                split_mismatches += 1
                continue
            vector = row_to_vector(row, feature_columns)
            if vector is None:
                invalid_rows += 1
                continue
            records.append(
                CalibrationRecord(
                    cell_id=str(row["cell_id"]),
                    vector=vector.tolist(),
                    video_id=_infer_video_id(row),
                    time_index=_infer_time_index(row),
                )
            )

    if split_mismatches:
        raise ConfigError(f"{feature_path} contains {split_mismatches} row(s) outside split='train'")

    if not settings.enabled:
        return _result(
            records=records,
            calibration_records=[],
            header=header,
            rows_read=rows_read,
            invalid_rows=invalid_rows,
            split_mismatches=split_mismatches,
            settings=settings,
            enabled=False,
            no_validation_mode=False,
            split_method="disabled",
            reason="calibration_disabled",
        )

    if len(records) < settings.min_train_core_rows + settings.min_calibration_rows:
        return _no_validation_result(records, header, rows_read, invalid_rows, split_mismatches, settings, "insufficient_rows")

    split = _split_by_video(records, settings) if settings.prefer == "video" else None
    if split is None:
        split = _split_by_time(records, settings)
    if split is None and settings.prefer == "time":
        split = _split_by_video(records, settings)
    if split is None:
        return _no_validation_result(
            records,
            header,
            rows_read,
            invalid_rows,
            split_mismatches,
            settings,
            "insufficient_video_or_time_metadata",
        )

    train_records, calibration_records, method = split
    return _result(
        records=train_records,
        calibration_records=calibration_records,
        header=header,
        rows_read=rows_read,
        invalid_rows=invalid_rows,
        split_mismatches=split_mismatches,
        settings=settings,
        enabled=True,
        no_validation_mode=False,
        split_method=method,
        reason="ok",
    )


def _split_by_video(
    records: list[CalibrationRecord],
    settings: CalibrationSettings,
) -> tuple[list[CalibrationRecord], list[CalibrationRecord], str] | None:
    groups: dict[str, list[CalibrationRecord]] = {}
    for record in records:
        if not record.video_id:
            return None
        groups.setdefault(record.video_id, []).append(record)
    if len(groups) < 2:
        return None

    ordered_groups = [(video_id, groups[video_id]) for video_id in sorted(groups)]
    best: tuple[float, list[CalibrationRecord], list[CalibrationRecord]] | None = None
    target = max(settings.min_calibration_rows, int(math.ceil(len(records) * settings.fraction)))
    for calibration_group_count in range(1, len(ordered_groups)):
        calibration_groups = ordered_groups[-calibration_group_count:]
        train_groups = ordered_groups[:-calibration_group_count]
        train_records = [record for _, group in train_groups for record in group]
        calibration_records = [record for _, group in calibration_groups for record in group]
        if _has_enough_rows(train_records, calibration_records, settings):
            score = abs(len(calibration_records) - target)
            if best is None or score < best[0]:
                best = (score, train_records, calibration_records)

    if best is None:
        return None
    return best[1], best[2], "video"


def _split_by_time(
    records: list[CalibrationRecord],
    settings: CalibrationSettings,
) -> tuple[list[CalibrationRecord], list[CalibrationRecord], str] | None:
    if any(record.time_index is None for record in records):
        return None
    grouped: dict[tuple[str, int], list[CalibrationRecord]] = {}
    for record in records:
        grouped.setdefault((record.video_id, int(record.time_index or 0)), []).append(record)
    ordered_groups = [(key, grouped[key]) for key in sorted(grouped)]
    if len(ordered_groups) < 2:
        return None
    target = max(settings.min_calibration_rows, int(math.ceil(len(records) * settings.fraction)))
    best: tuple[float, list[CalibrationRecord], list[CalibrationRecord]] | None = None
    for calibration_group_count in range(1, len(ordered_groups)):
        calibration_groups = ordered_groups[-calibration_group_count:]
        train_groups = ordered_groups[:-calibration_group_count]
        train_records = [record for _, group in train_groups for record in group]
        calibration_records = [record for _, group in calibration_groups for record in group]
        if _has_enough_rows(train_records, calibration_records, settings):
            score = abs(len(calibration_records) - target)
            if best is None or score < best[0]:
                best = (score, train_records, calibration_records)

    if best is None:
        return None
    train_records = best[1]
    calibration_records = best[2]
    if not _has_enough_rows(train_records, calibration_records, settings):
        return None
    return train_records, calibration_records, "time_block"


def _has_enough_rows(
    train_records: list[CalibrationRecord],
    calibration_records: list[CalibrationRecord],
    settings: CalibrationSettings,
) -> bool:
    return (
        len(train_records) >= settings.min_train_core_rows
        and len(calibration_records) >= settings.min_calibration_rows
    )


def _no_validation_result(
    records: list[CalibrationRecord],
    header: list[str],
    rows_read: int,
    invalid_rows: int,
    split_mismatches: int,
    settings: CalibrationSettings,
    reason: str,
) -> CalibrationSplitResult:
    return _result(
        records=records,
        calibration_records=[],
        header=header,
        rows_read=rows_read,
        invalid_rows=invalid_rows,
        split_mismatches=split_mismatches,
        settings=settings,
        enabled=True,
        no_validation_mode=True,
        split_method="no_validation_mode",
        reason=reason,
    )


def _result(
    records: list[CalibrationRecord],
    calibration_records: list[CalibrationRecord],
    header: list[str],
    rows_read: int,
    invalid_rows: int,
    split_mismatches: int,
    settings: CalibrationSettings,
    enabled: bool,
    no_validation_mode: bool,
    split_method: str,
    reason: str,
) -> CalibrationSplitResult:
    rows_loaded = len(records) + len(calibration_records)
    metadata = {
        "enabled": enabled,
        "no_validation_mode": no_validation_mode,
        "split_method": split_method,
        "reason": reason,
        "fraction": settings.fraction,
        "min_train_core_rows": settings.min_train_core_rows,
        "min_calibration_rows": settings.min_calibration_rows,
        "prefer": settings.prefer,
        "rows_read": rows_read,
        "rows_loaded": rows_loaded,
        "train_core_rows_loaded": len(records),
        "calibration_rows_loaded": len(calibration_records),
        "invalid_rows": invalid_rows,
        "split_mismatches": split_mismatches,
        "video_ids_train_core": sorted({record.video_id for record in records if record.video_id}),
        "video_ids_calibration": sorted({record.video_id for record in calibration_records if record.video_id}),
    }
    return CalibrationSplitResult(
        train_core_by_cell=_by_cell(records),
        calibration_by_cell=_by_cell(calibration_records),
        header=header,
        rows_read=rows_read,
        rows_loaded=rows_loaded,
        train_core_rows_loaded=len(records),
        calibration_rows_loaded=len(calibration_records),
        invalid_rows=invalid_rows,
        split_mismatches=split_mismatches,
        enabled=enabled,
        no_validation_mode=no_validation_mode,
        split_method=split_method,
        reason=reason,
        threshold_source="no_validation_default" if no_validation_mode else "config",
        metadata=metadata,
    )


def _by_cell(records: list[CalibrationRecord]) -> dict[str, list[list[float]]]:
    by_cell: dict[str, list[list[float]]] = {}
    for record in records:
        by_cell.setdefault(record.cell_id, []).append(record.vector)
    return by_cell


def _infer_video_id(row: dict[str, str]) -> str:
    video_id = str(row.get("video_id", "")).strip()
    if video_id:
        return video_id
    cube_id = str(row.get("cube_id", "")).strip()
    match = re.match(r"(.+?)_?\d+_+\d+$", cube_id)
    if match:
        return match.group(1).rstrip("_")
    return ""


def _infer_time_index(row: dict[str, str]) -> int | None:
    for key in ("center_frame_id", "start_frame_id", "end_frame_id"):
        value = _to_int(row.get(key))
        if value is not None:
            return value
    cube_id = str(row.get("cube_id", ""))
    matches = re.findall(r"\d+", cube_id)
    if matches:
        return int(matches[-1])
    return None


def _to_int(value: Any) -> int | None:
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return None
