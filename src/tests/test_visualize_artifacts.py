from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

import yaml

from kpdl_visualize.artifacts import ArtifactLocator


def test_artifact_locator_resolves_dataset_paths() -> None:
    with _temp_project() as root:
        config_path = _write_config(root)

        paths = ArtifactLocator.from_config_path(config_path, project_root=root).resolve()

        assert paths.dataset == "demo"
        assert paths.preprocessed_dir == root / "outputs" / "preprocessed" / "demo"
        assert paths.train_features == paths.preprocessed_dir / "features_train.csv"
        assert paths.model_manifest == root / "outputs" / "models" / "demo" / "model_manifest.json"
        assert paths.rule_manifest == root / "outputs" / "rules" / "demo" / "rule_manifest.json"
        assert paths.metrics == root / "outputs" / "evaluation" / "demo" / "metrics.json"


def test_stage_files_group_expected_artifacts() -> None:
    with _temp_project() as root:
        paths = ArtifactLocator.from_config_path(_write_config(root), project_root=root).resolve()

        assert set(paths.stage_files("preprocess")) == {
            "preprocess_stats",
            "grid",
            "features_train",
            "features_test",
        }
        assert set(paths.stage_files("evaluate")) == {"metrics", "frame_labels", "fp_fn_analysis"}


@contextmanager
def _temp_project() -> Iterator[Path]:
    with TemporaryDirectory(dir=Path.cwd()) as directory:
        yield Path(directory)


def _write_config(root: Path) -> Path:
    config = {
        "data": {
            "dataset": "demo",
            "root": "dataset/demo",
            "train_path": "Train",
            "test_path": "Test",
        },
        "video": {
            "input_type": "frame_sequence",
            "resize_width": 64,
            "resize_height": 48,
        },
        "grid": {"rows": 2, "cols": 3},
        "cube": {"length": 5, "stride": 1},
        "features": {"motion_method": "frame_diff", "direction_bins": 8},
        "output": {
            "root": "outputs/preprocessed",
            "model_root": "outputs/models",
            "result_root": "outputs/results",
        },
        "model": {
            "type": "minibatch_kmeans",
            "clusters_per_cell": 2,
            "min_samples_per_cell": 5,
        },
        "scoring": {"feature_columns": ["foreground_ratio"]},
        "rules": {"enabled": True, "output_root": "outputs/rules"},
        "evaluation": {"output_root": "outputs/evaluation"},
    }
    path = root / "config.yaml"
    path.write_text(yaml.safe_dump(config), encoding="utf-8")
    return path
