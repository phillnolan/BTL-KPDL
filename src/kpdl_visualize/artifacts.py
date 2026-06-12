from __future__ import annotations

from pathlib import Path

from kpdl_anomaly.config import AnomalyConfig, load_anomaly_config

from .schema import ArtifactPaths, StageName


class ArtifactLocator:
    """Resolve read-only pipeline artifact paths from an anomaly config."""

    def __init__(self, config: AnomalyConfig) -> None:
        self.config = config

    @classmethod
    def from_config_path(
        cls,
        config_path: str | Path,
        *,
        project_root: str | Path | None = None,
    ) -> "ArtifactLocator":
        root = Path(project_root).resolve() if project_root is not None else Path.cwd().resolve()
        config = load_anomaly_config(config_path, project_root=root)
        return cls(config)

    def resolve(self) -> ArtifactPaths:
        config = self.config
        dataset = config.dataset
        rules_dir = config.rules.output_root / dataset
        evaluation_dir = config.evaluation.output_root / dataset
        return ArtifactPaths(
            dataset=dataset,
            config_path=Path(config.config_path),
            project_root=Path(config.project_root),
            preprocessed_dir=config.preprocessed_dir,
            train_features=config.train_feature_path,
            test_features=config.test_feature_path,
            grid=config.grid_path,
            preprocess_stats=config.preprocess_stats_path,
            model_dir=config.model_dir,
            model_manifest=config.model_dir / "model_manifest.json",
            thresholds=config.model_dir / "thresholds.json",
            feature_stats=config.model_dir / "feature_stats.json",
            calibration_split=config.model_dir / "calibration_split.json",
            rules_dir=rules_dir,
            rule_manifest=rules_dir / "rule_manifest.json",
            rules=rules_dir / "rules.json",
            token_stats=rules_dir / "token_stats.json",
            itemsets=rules_dir / "itemsets.json",
            result_dir=config.result_dir,
            frame_scores=config.result_dir / "frame_scores.csv",
            cell_scores=config.result_dir / "cell_scores.csv",
            alerts=config.result_dir / "alerts.json",
            scoring_stats=config.result_dir / "scoring_stats.json",
            evaluation_dir=evaluation_dir,
            metrics=evaluation_dir / "metrics.json",
            frame_labels=evaluation_dir / "frame_labels.csv",
            fp_fn_analysis=evaluation_dir / "fp_fn_analysis.json",
        )

    def missing_files(self, stage: StageName) -> dict[str, Path]:
        paths = self.resolve().stage_files(stage)
        return {name: path for name, path in paths.items() if not path.exists()}
