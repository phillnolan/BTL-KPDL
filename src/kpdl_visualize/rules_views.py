from __future__ import annotations

from typing import Any

import numpy as np

from .figures import FigureSession


def add_top_rules_figure(session: FigureSession, *, dataset: str, rules: list[dict[str, Any]]) -> None:
    top_rules = sorted(rules, key=lambda item: float(item.get("lift", 0.0) or 0.0), reverse=True)[:10]
    if not top_rules:
        session.add_warning("rules: rules.json has no rules.")
        return
    result = session.new_figure(title=f"{dataset} top rules by lift", stage="rules")
    if result is None:
        return
    figure, axes = result
    labels = [str(rule.get("rule_id", index + 1)) for index, rule in enumerate(top_rules)]
    values = [float(rule.get("lift", 0.0) or 0.0) for rule in top_rules]
    axes.barh(labels, values, color="#175e8f")
    axes.invert_yaxis()
    axes.set_xlabel("lift")
    axes.grid(axis="x", alpha=0.25)
    figure.tight_layout()


def add_rule_metric_scatter(session: FigureSession, *, dataset: str, rules: list[dict[str, Any]]) -> None:
    if not rules:
        session.add_warning("rules: rules.json has no metric rows.")
        return
    support = np.array([float(rule.get("support", 0.0) or 0.0) for rule in rules], dtype=float)
    confidence = np.array([float(rule.get("confidence", 0.0) or 0.0) for rule in rules], dtype=float)
    lift = np.array([float(rule.get("lift", 0.0) or 0.0) for rule in rules], dtype=float)
    result = session.new_figure(title=f"{dataset} rule support/confidence/lift", stage="rules")
    if result is None:
        return
    figure, axes = result
    points = axes.scatter(support, confidence, c=lift, cmap="viridis", s=28)
    axes.set_xlabel("support")
    axes.set_ylabel("confidence")
    axes.grid(alpha=0.25)
    figure.colorbar(points, ax=axes, label="lift")
    figure.tight_layout()


def add_token_frequency_figure(session: FigureSession, *, dataset: str, token_stats: dict[str, Any]) -> None:
    tokens = token_stats.get("tokens", []) if isinstance(token_stats, dict) else []
    top_tokens = tokens[:12]
    if not top_tokens:
        session.add_warning("rules: token_stats.json has no tokens.")
        return
    result = session.new_figure(title=f"{dataset} top token frequency", stage="rules")
    if result is None:
        return
    figure, axes = result
    labels = [_short_label(str(item.get("token", ""))) for item in top_tokens]
    values = [int(item.get("count", 0) or 0) for item in top_tokens]
    axes.barh(labels, values, color="#2f7d5b")
    axes.invert_yaxis()
    axes.set_xlabel("count")
    axes.grid(axis="x", alpha=0.25)
    figure.tight_layout()


def add_rule_summary_figure(session: FigureSession, *, dataset: str, manifest: dict[str, Any]) -> None:
    metrics = ("num_transactions", "num_itemsets", "num_rules")
    values = [int(manifest.get(metric, 0) or 0) for metric in metrics]
    result = session.new_figure(title=f"{dataset} rule mining summary", stage="rules")
    if result is None:
        return
    figure, axes = result
    axes.bar(metrics, values, color="#24435c")
    axes.tick_params(axis="x", rotation=15)
    axes.set_ylabel("count")
    axes.grid(axis="y", alpha=0.25)
    figure.tight_layout()


def _short_label(value: str, *, limit: int = 28) -> str:
    if len(value) <= limit:
        return value
    return value[: limit - 1] + "..."
