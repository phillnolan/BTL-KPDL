from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

StageName = Literal["preprocess", "train", "rules", "test", "evaluate"]
ModeName = Literal["full"]

STAGES: tuple[StageName, ...] = ("preprocess", "train", "rules", "test", "evaluate")


@dataclass(frozen=True)
class VisualizationRequest:
    config_path: Path
    stage: StageName | None = None
    mode: ModeName | None = "full"
    max_figures: int = 8
    video_id: str | None = None
    score_column: str = "smoothed_frame_score"

    @property
    def is_full_mode(self) -> bool:
        return self.mode == "full" and self.stage is None

    @property
    def selected_stages(self) -> tuple[StageName, ...]:
        if self.stage is not None:
            return (self.stage,)
        return STAGES


@dataclass(frozen=True)
class VisualizationRunResult:
    selected_stages: tuple[StageName, ...]
    figure_count: int
    warnings: tuple[str, ...]


@dataclass(frozen=True)
class ArtifactPaths:
    dataset: str
    config_path: Path
    project_root: Path
    preprocessed_dir: Path
    train_features: Path
    test_features: Path
    grid: Path
    preprocess_stats: Path
    model_dir: Path
    model_manifest: Path
    thresholds: Path
    feature_stats: Path
    calibration_split: Path
    rules_dir: Path
    rule_manifest: Path
    rules: Path
    token_stats: Path
    itemsets: Path
    result_dir: Path
    frame_scores: Path
    cell_scores: Path
    alerts: Path
    scoring_stats: Path
    evaluation_dir: Path
    metrics: Path
    frame_labels: Path
    fp_fn_analysis: Path

    def stage_files(self, stage: StageName) -> dict[str, Path]:
        if stage == "preprocess":
            return {
                "preprocess_stats": self.preprocess_stats,
                "grid": self.grid,
                "features_train": self.train_features,
                "features_test": self.test_features,
            }
        if stage == "train":
            return {
                "model_manifest": self.model_manifest,
                "thresholds": self.thresholds,
                "feature_stats": self.feature_stats,
                "calibration_split": self.calibration_split,
            }
        if stage == "rules":
            return {
                "rule_manifest": self.rule_manifest,
                "rules": self.rules,
                "token_stats": self.token_stats,
                "itemsets": self.itemsets,
            }
        if stage == "test":
            return {
                "frame_scores": self.frame_scores,
                "cell_scores": self.cell_scores,
                "alerts": self.alerts,
                "scoring_stats": self.scoring_stats,
            }
        if stage == "evaluate":
            return {
                "metrics": self.metrics,
                "frame_labels": self.frame_labels,
                "fp_fn_analysis": self.fp_fn_analysis,
            }
        raise ValueError(f"Unsupported stage: {stage!r}")


@dataclass(frozen=True)
class NumericSummary:
    count: int
    mean: float
    max: float
    min: float


@dataclass(frozen=True)
class CellAggregate:
    cell_id: str
    row: int | None
    col: int | None
    count: int
    mean: float
    max: float


@dataclass(frozen=True)
class ConfusionCounts:
    threshold: float
    tp: int
    fp: int
    tn: int
    fn: int
    precision: float
    recall: float
    f1: float
