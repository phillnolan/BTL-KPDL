from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from typing import Any

import numpy as np
from sklearn.cluster import MiniBatchKMeans
from sklearn.metrics import silhouette_score

from .config import AnomalyConfig


@dataclass(frozen=True)
class DynamicKSelection:
    selected_k: int
    status: str
    selection_metric: str
    score: float | None
    candidate_scores: list[dict[str, float]]
    sample_count: int
    sample_count_used: int
    sample_cap: int
    min_k: int
    max_k: int
    cache_key: str
    cache_status: str
    data_hash: str
    fallback_reason: str | None

    def to_metadata(self) -> dict[str, Any]:
        return asdict(self)


def select_dynamic_k(values: np.ndarray, config: AnomalyConfig, cell_id: str) -> DynamicKSelection:
    array = _canonical_values(np.asarray(values, dtype=np.float64))
    sample_count = int(array.shape[0])
    sample_cap = int(config.dynamic_k.sample_cap)
    data_hash = hash_training_values(array)
    cache_key = build_dynamic_k_cache_key(
        dataset=config.dataset,
        cell_id=cell_id,
        feature_columns=config.feature_columns,
        random_state=config.random_state,
        min_k=config.dynamic_k.min_k,
        max_k=config.dynamic_k.max_k,
        selection_metric=config.dynamic_k.selection_metric,
        sample_cap=sample_cap,
        data_hash=data_hash,
    )

    if not config.dynamic_k.enabled:
        return _fallback_selection(
            values=array,
            config=config,
            sample_count=sample_count,
            sample_count_used=min(sample_count, sample_cap),
            cache_key=cache_key,
            data_hash=data_hash,
            status="disabled",
            reason="dynamic_k_disabled",
        )

    sampled = _sample_values(array, sample_cap=sample_cap, random_state=config.random_state)
    sample_count_used = int(sampled.shape[0])
    candidates = _candidate_ks(sample_count_used, config.dynamic_k.min_k, config.dynamic_k.max_k, config.dynamic_k.selection_metric)
    if not candidates:
        return _fallback_selection(
            values=array,
            config=config,
            sample_count=sample_count,
            sample_count_used=sample_count_used,
            cache_key=cache_key,
            data_hash=data_hash,
            status="fallback",
            reason="insufficient_samples_for_dynamic_k",
        )

    candidate_scores = _score_candidates(sampled, candidates, config)
    if not candidate_scores:
        return _fallback_selection(
            values=array,
            config=config,
            sample_count=sample_count,
            sample_count_used=sample_count_used,
            cache_key=cache_key,
            data_hash=data_hash,
            status="fallback",
            reason="metric_not_feasible",
        )

    selected = _select_candidate(candidate_scores, config.dynamic_k.selection_metric)
    return DynamicKSelection(
        selected_k=int(selected["k"]),
        status="selected",
        selection_metric=config.dynamic_k.selection_metric,
        score=float(selected["score"]),
        candidate_scores=candidate_scores,
        sample_count=sample_count,
        sample_count_used=sample_count_used,
        sample_cap=sample_cap,
        min_k=config.dynamic_k.min_k,
        max_k=config.dynamic_k.max_k,
        cache_key=cache_key,
        cache_status="miss",
        data_hash=data_hash,
        fallback_reason=None,
    )


def build_dynamic_k_cache_key(
    dataset: str,
    cell_id: str,
    feature_columns: list[str],
    random_state: int,
    min_k: int,
    max_k: int,
    selection_metric: str,
    sample_cap: int,
    data_hash: str,
) -> str:
    payload = {
        "dataset": dataset,
        "cell_id": cell_id,
        "feature_columns": list(feature_columns),
        "random_state": int(random_state),
        "min_k": int(min_k),
        "max_k": int(max_k),
        "selection_metric": selection_metric,
        "sample_cap": int(sample_cap),
        "data_hash": data_hash,
    }
    raw_key = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(raw_key.encode("utf-8")).hexdigest()
    return f"dynamic-k:{digest}"


def hash_training_values(values: np.ndarray) -> str:
    array = _canonical_values(np.asarray(values, dtype=np.float64))
    digest = hashlib.sha256()
    digest.update(str(array.shape).encode("utf-8"))
    digest.update(array.tobytes())
    return digest.hexdigest()


def _sample_values(values: np.ndarray, sample_cap: int, random_state: int) -> np.ndarray:
    if values.shape[0] <= sample_cap:
        return values
    rng = np.random.default_rng(random_state)
    indices = np.sort(rng.choice(values.shape[0], size=sample_cap, replace=False))
    return values[indices]


def _canonical_values(values: np.ndarray) -> np.ndarray:
    array = np.asarray(values, dtype=np.float64)
    if array.ndim == 1:
        array = array.reshape(-1, 1)
    if array.shape[0] <= 1:
        return np.ascontiguousarray(array)
    keys = tuple(array[:, column] for column in range(array.shape[1] - 1, -1, -1))
    order = np.lexsort(keys)
    return np.ascontiguousarray(array[order])


def _candidate_ks(sample_count: int, min_k: int, max_k: int, metric: str) -> list[int]:
    upper = min(max_k, sample_count - 1 if metric == "silhouette" else sample_count)
    lower = max(2, min_k)
    if upper < lower:
        return []
    return list(range(lower, upper + 1))


def _score_candidates(values: np.ndarray, candidates: list[int], config: AnomalyConfig) -> list[dict[str, float]]:
    scores: list[dict[str, float]] = []
    unique_sample_count = int(np.unique(values, axis=0).shape[0])
    for k in candidates:
        if unique_sample_count < k:
            continue
        model = MiniBatchKMeans(
            n_clusters=k,
            batch_size=min(config.batch_size, values.shape[0]),
            max_iter=config.max_iter,
            random_state=config.random_state,
            n_init=10,
        )
        labels = model.fit_predict(values)
        if config.dynamic_k.selection_metric == "silhouette":
            unique_labels = np.unique(labels)
            if unique_labels.size < 2 or unique_labels.size >= values.shape[0]:
                continue
            score = float(silhouette_score(values, labels))
        else:
            score = float(model.inertia_)
        scores.append({"k": float(k), "score": score})
    return scores


def _select_candidate(candidate_scores: list[dict[str, float]], metric: str) -> dict[str, float]:
    if metric == "silhouette":
        return max(candidate_scores, key=lambda item: (item["score"], -item["k"]))
    return _select_elbow_candidate(candidate_scores)


def _select_elbow_candidate(candidate_scores: list[dict[str, float]]) -> dict[str, float]:
    ordered = sorted(candidate_scores, key=lambda item: item["k"])
    if len(ordered) <= 2:
        return min(ordered, key=lambda item: item["score"])

    first = np.array([ordered[0]["k"], ordered[0]["score"]], dtype=np.float64)
    last = np.array([ordered[-1]["k"], ordered[-1]["score"]], dtype=np.float64)
    line = last - first
    line_norm = float(np.linalg.norm(line))
    if line_norm <= 1.0e-12:
        return min(ordered, key=lambda item: item["k"])

    best = ordered[0]
    best_distance = -1.0
    for item in ordered:
        point = np.array([item["k"], item["score"]], dtype=np.float64)
        distance = abs(float(line[0] * (first[1] - point[1]) - line[1] * (first[0] - point[0]))) / line_norm
        if distance > best_distance:
            best = item
            best_distance = distance
    return best


def _fallback_selection(
    values: np.ndarray,
    config: AnomalyConfig,
    sample_count: int,
    sample_count_used: int,
    cache_key: str,
    data_hash: str,
    status: str,
    reason: str,
) -> DynamicKSelection:
    selected_k = min(config.clusters_per_cell, sample_count) if sample_count > 0 else 0
    if selected_k > 0:
        selected_k = max(1, selected_k)
    cache_status = "not_applicable" if status == "disabled" else "miss"
    fallback_reason = None if status == "disabled" else reason
    return DynamicKSelection(
        selected_k=selected_k,
        status=status,
        selection_metric=config.dynamic_k.selection_metric,
        score=None,
        candidate_scores=[],
        sample_count=sample_count,
        sample_count_used=sample_count_used,
        sample_cap=config.dynamic_k.sample_cap,
        min_k=config.dynamic_k.min_k,
        max_k=config.dynamic_k.max_k,
        cache_key=cache_key,
        cache_status=cache_status,
        data_hash=data_hash,
        fallback_reason=fallback_reason,
    )
