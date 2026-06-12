from __future__ import annotations

import json
from typing import Any


EXPLANATION_SCHEMA_VERSION = "spec_9.explanation.v1"
EXPLANATION_TYPES = {"distance", "component", "rule"}


def build_explanation_contributions(
    components: list[dict[str, Any]],
    cell_contributions: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    contributions: list[dict[str, Any]] = []
    for cell in cell_contributions:
        contributions.append(_distance_contribution(cell))
    for component in components:
        contributions.append(_component_contribution(component))
    for cell in cell_contributions:
        for rule in cell.get("rule_contributions", []):
            if isinstance(rule, dict):
                contributions.append(_rule_contribution(cell, rule))

    contributions.sort(
        key=lambda item: (
            -float(item["contribution_score"]),
            _type_order(str(item["contribution_type"])),
            str(item.get("cell_id") or ""),
            str(item.get("rule_id") or ""),
        )
    )
    for rank, item in enumerate(contributions, start=1):
        item["explanation_rank"] = rank
    return [_without_nulls(item) for item in contributions]


def parse_explanation_contributions(value: str | list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    if value is None or value == "":
        return []
    if isinstance(value, str):
        raw = json.loads(value)
    else:
        raw = value
    if not isinstance(raw, list):
        raise ValueError("explanation_contributions must be a JSON array")
    parsed = []
    for item in raw:
        if not isinstance(item, dict):
            raise ValueError("explanation contribution entries must be JSON objects")
        contribution = _base_contribution(
            contribution_type=str(item.get("contribution_type", "")),
            score_name=str(item.get("score_name", "")),
            contribution_score=_float_value(item.get("contribution_score", 0.0)),
            reason=str(item.get("reason", "")),
        )
        contribution.update(item)
        contribution["schema_version"] = str(item.get("schema_version") or EXPLANATION_SCHEMA_VERSION)
        contribution["contribution_score"] = _float_value(contribution.get("contribution_score", 0.0))
        contribution["explanation_rank"] = _optional_int(contribution.get("explanation_rank"))
        parsed.append(contribution)
    return parsed


def explanation_reason(contribution: dict[str, Any]) -> str:
    reason = str(contribution.get("reason", "")).strip()
    if reason:
        return reason
    contribution_type = str(contribution.get("contribution_type", ""))
    score = _float_value(contribution.get("contribution_score", 0.0))
    if contribution_type == "component":
        return "component={component_id} contributed score={score:.6f}".format(
            component_id=contribution.get("component_id"),
            score=score,
        )
    if contribution_type == "rule":
        return "rule={rule_id} contributed score={score:.6f}".format(
            rule_id=contribution.get("rule_id"),
            score=score,
        )
    return "cell={cell_id} distance contributed score={score:.6f}".format(
        cell_id=contribution.get("cell_id"),
        score=score,
    )


def _distance_contribution(cell: dict[str, Any]) -> dict[str, Any]:
    cell_id = str(cell.get("cell_id", ""))
    distance_score = _float_value(cell.get("cluster_distance_score", 0.0))
    contribution = _base_contribution(
        contribution_type="distance",
        score_name="cluster_distance_score",
        contribution_score=distance_score,
        reason=(
            "cell={cell_id} cluster_distance={distance:.6f} threshold={threshold:.6f} "
            "distance_score={score:.6f}"
        ).format(
            cell_id=cell_id,
            distance=_float_value(cell.get("cluster_distance", 0.0)),
            threshold=_float_value(cell.get("cluster_threshold", 0.0)),
            score=distance_score,
        ),
    )
    _copy_cell_fields(contribution, cell)
    contribution.update(
        {
            "cluster_distance": _float_value(cell.get("cluster_distance", 0.0)),
            "cluster_threshold": _float_value(cell.get("cluster_threshold", 0.0)),
            "cluster_distance_score": distance_score,
            "temporal_change_score": _float_value(cell.get("temporal_change_score", 0.0)),
            "cell_score": _float_value(cell.get("score", cell.get("cell_score", 0.0))),
            "nearest_cluster": _optional_int(cell.get("nearest_cluster")),
        }
    )
    return contribution


def _component_contribution(component: dict[str, Any]) -> dict[str, Any]:
    component_id = str(component.get("component_id", ""))
    score = _float_value(component.get("score", 0.0))
    contribution = _base_contribution(
        contribution_type="component",
        score_name="component_score",
        contribution_score=score,
        reason="component={component_id} area={area} score={score:.6f}".format(
            component_id=component_id,
            area=int(_float_value(component.get("area", 0))),
            score=score,
        ),
    )
    contribution.update(
        {
            "component_id": component_id,
            "component_cells": [str(cell) for cell in component.get("cells", [])],
            "component_area": int(_float_value(component.get("area", 0))),
            "component_status": str(component.get("status", "")),
            "component_score": score,
        }
    )
    return contribution


def _rule_contribution(cell: dict[str, Any], rule: dict[str, Any]) -> dict[str, Any]:
    contribution_score = _float_value(rule.get("contribution_score", 0.0))
    contribution = _base_contribution(
        contribution_type="rule",
        score_name="rule_contribution_score",
        contribution_score=contribution_score,
        reason=str(rule.get("reason", "")),
    )
    _copy_cell_fields(contribution, cell)
    contribution.update(
        {
            "rule_id": str(rule.get("rule_id", "")),
            "antecedent": [str(item) for item in rule.get("antecedent", [])],
            "consequent": [str(item) for item in rule.get("consequent", [])],
            "missing": [str(item) for item in rule.get("missing", [])],
            "support": _float_value(rule.get("support", 0.0)),
            "confidence": _float_value(rule.get("confidence", 0.0)),
            "lift": _float_value(rule.get("lift", 0.0)),
            "weight_by": str(rule.get("weight_by", "")),
        }
    )
    return contribution


def _base_contribution(
    contribution_type: str,
    score_name: str,
    contribution_score: float,
    reason: str,
) -> dict[str, Any]:
    return {
        "schema_version": EXPLANATION_SCHEMA_VERSION,
        "explanation_rank": None,
        "contribution_type": contribution_type,
        "score_name": score_name,
        "contribution_score": float(contribution_score),
        "reason": reason,
        "cell_id": None,
        "cell_row": None,
        "cell_col": None,
        "cell_rank": None,
        "component_id": None,
        "component_cells": [],
        "component_area": None,
        "component_status": None,
        "component_score": None,
        "cluster_distance": None,
        "cluster_threshold": None,
        "cluster_distance_score": None,
        "temporal_change_score": None,
        "cell_score": None,
        "nearest_cluster": None,
        "rule_id": None,
        "antecedent": [],
        "consequent": [],
        "missing": [],
        "support": None,
        "confidence": None,
        "lift": None,
        "weight_by": None,
    }


def _copy_cell_fields(target: dict[str, Any], cell: dict[str, Any]) -> None:
    target.update(
        {
            "cell_id": str(cell.get("cell_id", "")),
            "cell_row": str(cell.get("cell_row", "")),
            "cell_col": str(cell.get("cell_col", "")),
            "cell_rank": _optional_int(cell.get("rank")),
            "component_id": str(cell.get("component_id", "")),
            "component_area": _optional_int(cell.get("component_area")),
            "component_status": str(cell.get("component_status", "")),
            "component_score": _optional_float(cell.get("component_score")),
        }
    )


def _type_order(contribution_type: str) -> int:
    if contribution_type == "distance":
        return 0
    if contribution_type == "component":
        return 1
    if contribution_type == "rule":
        return 2
    return 3


def _optional_int(value: Any) -> int | None:
    if value is None or value == "":
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _optional_float(value: Any) -> float | None:
    if value is None or value == "":
        return None
    return _float_value(value)


def _float_value(value: Any) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _without_nulls(contribution: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in contribution.items() if value is not None}
