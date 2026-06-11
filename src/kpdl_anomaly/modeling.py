from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
from sklearn.cluster import MiniBatchKMeans
from sklearn.preprocessing import StandardScaler

from .config import AnomalyConfig
from .dynamic_k import (
    DynamicKSelection,
    build_dynamic_k_cache_key,
    hash_training_values,
    select_dynamic_k,
)
from .thresholds import summarize_distances


@dataclass
class TrainingResult:
    models: dict[str, MiniBatchKMeans]
    scalers: dict[str, StandardScaler]
    thresholds: dict[str, dict[str, Any]]
    feature_stats: dict[str, Any]
    k_selection_summary: dict[str, Any]
    num_models_trained: int
    num_fallback_cells: int


def train_per_cell(
    features_by_cell: dict[str, list[list[float]]],
    cell_ids: list[str],
    config: AnomalyConfig,
    threshold_source: str | None = None,
) -> TrainingResult:
    models: dict[str, MiniBatchKMeans] = {}
    scalers: dict[str, StandardScaler] = {}
    thresholds: dict[str, dict[str, Any]] = {}
    stats_by_cell: dict[str, dict[str, Any]] = {}
    num_models_trained = 0
    num_fallback_cells = 0
    threshold_source = threshold_source or ("no_validation_default" if config.no_validation_mode else "config")

    for cell_id in sorted(cell_ids):
        samples = features_by_cell.get(cell_id, [])
        sample_count = len(samples)
        if sample_count:
            raw_values = np.asarray(samples, dtype=np.float64)
            stats_by_cell[cell_id] = {
                "num_train_samples": sample_count,
                "feature_mean": np.mean(raw_values, axis=0).tolist(),
                "feature_std": np.std(raw_values, axis=0).tolist(),
            }
        else:
            raw_values = np.empty((0, len(config.feature_columns)), dtype=np.float64)
            stats_by_cell[cell_id] = {
                "num_train_samples": 0,
                "feature_mean": [],
                "feature_std": [],
            }

        if sample_count < config.min_samples_per_cell:
            k_metadata = _k_not_run_metadata(
                cell_id,
                raw_values,
                sample_count,
                config,
                "insufficient_samples_for_training",
            )
            stats_by_cell[cell_id].update(_cell_k_stats(k_metadata))
            thresholds[cell_id] = _fallback_threshold(cell_id, sample_count, "insufficient_samples", config, k_metadata)
            num_fallback_cells += 1
            continue

        scaler = StandardScaler()
        scaled_values = scaler.fit_transform(raw_values)
        k_selection = select_dynamic_k(scaled_values, config, cell_id)
        k_metadata = _k_selection_metadata(k_selection, config, data_space="scaled_features")
        n_clusters = min(int(k_selection.selected_k), sample_count)
        if n_clusters <= 0:
            k_metadata["k_selection_status"] = "not_trained"
            k_metadata["k_fallback_reason"] = "insufficient_samples_for_training"
            stats_by_cell[cell_id].update(_cell_k_stats(k_metadata))
            thresholds[cell_id] = _fallback_threshold(cell_id, sample_count, "insufficient_samples", config, k_metadata)
            num_fallback_cells += 1
            continue

        model = MiniBatchKMeans(
            n_clusters=n_clusters,
            batch_size=min(config.batch_size, sample_count),
            max_iter=config.max_iter,
            random_state=config.random_state,
            n_init=10,
        )
        model.fit(scaled_values)
        distances_by_cluster = model.transform(scaled_values)
        nearest_clusters = np.argmin(distances_by_cluster, axis=1)
        nearest_distances = distances_by_cluster[np.arange(sample_count), nearest_clusters]
        cluster_sizes = np.bincount(nearest_clusters, minlength=n_clusters).astype(int).tolist()

        threshold_stats = summarize_distances(
            nearest_distances,
            percentile=config.threshold_percentile,
            threshold_floor=config.threshold_floor,
            strategy=config.threshold.strategy,
            sigma_k=config.threshold.sigma_k,
            adaptive_factor=config.threshold.adaptive_factor,
            min_samples_for_adaptive=config.threshold.min_samples_for_adaptive,
            parameter_source=threshold_source,
        )
        threshold_stats.update(
            {
                "cell_id": cell_id,
                "model_status": "trained",
                "num_train_samples": sample_count,
                "num_clusters": n_clusters,
                "cluster_sizes": cluster_sizes,
            }
        )
        threshold_stats.update(k_metadata)
        thresholds[cell_id] = threshold_stats
        stats_by_cell[cell_id].update(_cell_k_stats(k_metadata))
        scalers[cell_id] = scaler
        models[cell_id] = model
        num_models_trained += 1

    k_selection_summary = _summarize_k_selection(thresholds, config)

    return TrainingResult(
        models=models,
        scalers=scalers,
        thresholds=thresholds,
        feature_stats={
            "feature_columns": config.feature_columns,
            "k_selection_summary": k_selection_summary,
            "cells": stats_by_cell,
        },
        k_selection_summary=k_selection_summary,
        num_models_trained=num_models_trained,
        num_fallback_cells=num_fallback_cells,
    )


def _fallback_threshold(
    cell_id: str,
    sample_count: int,
    status: str,
    config: AnomalyConfig,
    k_metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    payload = {
        "cell_id": cell_id,
        "model_status": status,
        "num_train_samples": sample_count,
        "num_clusters": 0,
        "cluster_sizes": [],
        "distance_mean": 0.0,
        "distance_std": 0.0,
        "distance_p95": 0.0,
        "distance_p99": 0.0,
        "base_threshold": 0.0,
        "final_threshold": 0.0,
        "threshold": 0.0,
        "threshold_strategy": config.threshold.strategy,
        "threshold_source": "fallback",
        "threshold_percentile": config.threshold.percentile,
        "sigma_k": config.threshold.sigma_k,
        "adaptive_factor": config.threshold.adaptive_factor,
        "adaptive_applied": False,
        "min_samples_for_adaptive": config.threshold.min_samples_for_adaptive,
        "threshold_floor": config.threshold_floor,
        "num_threshold_samples": sample_count,
    }
    payload.update(
        k_metadata
        or _k_not_run_metadata(
            cell_id,
            np.empty((0, len(config.feature_columns))),
            sample_count,
            config,
            status,
        )
    )
    return payload


def _k_selection_metadata(selection: DynamicKSelection, config: AnomalyConfig, data_space: str) -> dict[str, Any]:
    cache_status = "not_applicable" if selection.status == "disabled" else selection.cache_status
    fallback_reason = None if selection.status == "disabled" else selection.fallback_reason
    return {
        "dynamic_k_enabled": config.dynamic_k.enabled,
        "selected_k": int(selection.selected_k),
        "k_selection_status": selection.status,
        "k_selection_metric": selection.selection_metric,
        "k_selection_score": selection.score,
        "k_candidate_scores": selection.candidate_scores,
        "k_sample_count": selection.sample_count,
        "k_sample_count_used": selection.sample_count_used,
        "k_sample_cap": selection.sample_cap,
        "k_min": selection.min_k,
        "k_max": selection.max_k,
        "k_cache_key": selection.cache_key,
        "k_cache_status": cache_status,
        "k_data_hash": selection.data_hash,
        "k_data_space": data_space,
        "k_fallback_reason": fallback_reason,
    }


def _k_not_run_metadata(
    cell_id: str,
    values: np.ndarray,
    sample_count: int,
    config: AnomalyConfig,
    reason: str,
) -> dict[str, Any]:
    array = np.asarray(values, dtype=np.float64)
    if array.ndim == 1:
        array = array.reshape(-1, 1)
    data_hash = hash_training_values(array)
    cache_key = build_dynamic_k_cache_key(
        dataset=config.dataset,
        cell_id=cell_id,
        feature_columns=config.feature_columns,
        random_state=config.random_state,
        min_k=config.dynamic_k.min_k,
        max_k=config.dynamic_k.max_k,
        selection_metric=config.dynamic_k.selection_metric,
        sample_cap=config.dynamic_k.sample_cap,
        data_hash=data_hash,
    )
    return {
        "dynamic_k_enabled": config.dynamic_k.enabled,
        "selected_k": 0,
        "k_selection_status": "not_trained",
        "k_selection_metric": config.dynamic_k.selection_metric,
        "k_selection_score": None,
        "k_candidate_scores": [],
        "k_sample_count": sample_count,
        "k_sample_count_used": 0,
        "k_sample_cap": config.dynamic_k.sample_cap,
        "k_min": config.dynamic_k.min_k,
        "k_max": config.dynamic_k.max_k,
        "k_cache_key": cache_key,
        "k_cache_status": "not_applicable",
        "k_data_hash": data_hash,
        "k_data_space": "not_run",
        "k_fallback_reason": reason,
    }


def _cell_k_stats(k_metadata: dict[str, Any]) -> dict[str, Any]:
    return {
        "dynamic_k_enabled": k_metadata["dynamic_k_enabled"],
        "selected_k": k_metadata["selected_k"],
        "k_selection_status": k_metadata["k_selection_status"],
        "k_selection_metric": k_metadata["k_selection_metric"],
        "k_sample_count": k_metadata["k_sample_count"],
        "k_sample_count_used": k_metadata["k_sample_count_used"],
        "k_cache_status": k_metadata["k_cache_status"],
        "k_fallback_reason": k_metadata["k_fallback_reason"],
    }


def _summarize_k_selection(thresholds: dict[str, dict[str, Any]], config: AnomalyConfig) -> dict[str, Any]:
    selected_ks = [
        int(info["selected_k"])
        for info in thresholds.values()
        if info.get("model_status") == "trained" and int(info.get("selected_k", 0)) > 0
    ]
    status_counts: dict[str, int] = {}
    cache_status_counts: dict[str, int] = {}
    fallback_reasons: dict[str, int] = {}
    for info in thresholds.values():
        status = str(info.get("k_selection_status", "unknown"))
        cache_status = str(info.get("k_cache_status", "unknown"))
        reason = info.get("k_fallback_reason")
        status_counts[status] = status_counts.get(status, 0) + 1
        cache_status_counts[cache_status] = cache_status_counts.get(cache_status, 0) + 1
        if reason:
            reason_text = str(reason)
            fallback_reasons[reason_text] = fallback_reasons.get(reason_text, 0) + 1

    return {
        "dynamic_k_enabled": config.dynamic_k.enabled,
        "selection_metric": config.dynamic_k.selection_metric,
        "min_k": config.dynamic_k.min_k,
        "max_k": config.dynamic_k.max_k,
        "sample_cap": config.dynamic_k.sample_cap,
        "num_cells": len(thresholds),
        "num_trained_cells": len(selected_ks),
        "selected_k_min": min(selected_ks) if selected_ks else 0,
        "selected_k_max": max(selected_ks) if selected_ks else 0,
        "selected_k_values": selected_ks,
        "status_counts": status_counts,
        "cache_status_counts": cache_status_counts,
        "fallback_reasons": fallback_reasons,
    }
