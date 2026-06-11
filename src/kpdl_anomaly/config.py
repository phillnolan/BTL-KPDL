from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from kpdl_preprocess.config import ConfigError, copy_config, get_nested, load_config, resolve_path

from .schema import DEFAULT_FEATURE_COLUMNS


SRC_ROOT = Path(__file__).resolve().parents[1]
THRESHOLD_STRATEGIES = {"percentile", "sigma", "adaptive"}
DYNAMIC_K_METRICS = {"silhouette", "elbow"}
CELL_FILTERING_MODES = {"top_k", "score_threshold"}
RULE_WEIGHT_MODES = {"confidence", "support", "lift"}

CONFIG_PRESETS: dict[str, dict[str, Any]] = {
    "baseline": {
        "no_validation_mode": False,
        "model": {
            "clusters_per_cell": 5,
            "threshold_percentile": 99.0,
            "threshold": {
                "strategy": "percentile",
                "percentile": 99.0,
                "sigma_k": 3.0,
                "adaptive_factor": 1.0,
                "min_samples_for_adaptive": 50,
            },
            "dynamic_k": {
                "enabled": False,
                "min_k": 5,
                "max_k": 5,
                "selection_metric": "silhouette",
                "sample_cap": 5000,
            },
        },
        "scoring": {
            "cell_filtering_mode": "top_k",
            "cell_score_threshold": 0.50,
        },
        "rules": {
            "weight_by": "confidence",
        },
        "evaluation": {
            "output_root": "outputs/evaluation",
            "label_source": "auto",
            "score_columns": ["frame_score", "smoothed_frame_score"],
            "baseline_preset": "baseline",
            "improved_preset": "improved",
            "precision_drop_tolerance": 0.15,
            "fp_analysis_drop_threshold": 0.05,
        },
    },
    "improved": {
        "no_validation_mode": False,
        "model": {
            "clusters_per_cell": 5,
            "threshold_percentile": 99.5,
            "threshold": {
                "strategy": "adaptive",
                "percentile": 99.5,
                "sigma_k": 3.0,
                "adaptive_factor": 1.2,
                "min_samples_for_adaptive": 50,
            },
            "dynamic_k": {
                "enabled": True,
                "min_k": 2,
                "max_k": 8,
                "selection_metric": "silhouette",
                "sample_cap": 5000,
            },
        },
        "scoring": {
            "cell_filtering_mode": "score_threshold",
            "cell_score_threshold": 0.50,
        },
        "rules": {
            "enabled": True,
            "weight_by": "confidence",
        },
        "evaluation": {
            "output_root": "outputs/evaluation",
            "label_source": "auto",
            "score_columns": ["frame_score", "smoothed_frame_score"],
            "baseline_preset": "baseline",
            "improved_preset": "improved",
            "precision_drop_tolerance": 0.15,
            "fp_analysis_drop_threshold": 0.05,
        },
    },
}


@dataclass(frozen=True)
class ThresholdConfig:
    strategy: str
    percentile: float
    sigma_k: float
    adaptive_factor: float
    min_samples_for_adaptive: int


@dataclass(frozen=True)
class DynamicKConfig:
    enabled: bool
    min_k: int
    max_k: int
    selection_metric: str
    sample_cap: int


@dataclass(frozen=True)
class CellFilteringConfig:
    mode: str
    top_k: int
    score_threshold: float


@dataclass(frozen=True)
class EvaluationConfig:
    output_root: Path
    label_source: str
    score_columns: list[str]
    baseline_preset: str
    improved_preset: str
    precision_drop_tolerance: float
    fp_analysis_drop_threshold: float


@dataclass(frozen=True)
class RulesConfig:
    enabled: bool
    output_root: Path
    model_dir: Path | None
    algorithm: str
    min_support: float
    min_confidence: float
    min_lift: float
    max_itemset_size: int
    max_rules: int
    include_cell_token: bool
    include_cluster_token: bool
    include_brightness_token: bool
    include_direction_token: bool
    rare_itemset_size: int
    rare_support_floor: float
    rare_score_cap: float
    weight_by: str


@dataclass(frozen=True)
class AnomalyConfig:
    raw: dict[str, Any]
    config_path: Path
    project_root: Path
    dataset: str
    preprocessed_dir: Path
    train_feature_path: Path
    test_feature_path: Path
    grid_path: Path
    preprocess_stats_path: Path
    model_root: Path
    result_root: Path
    model_dir: Path
    result_dir: Path
    preset: str
    no_validation_mode: bool
    model_type: str
    clusters_per_cell: int
    min_samples_per_cell: int
    batch_size: int
    max_iter: int
    random_state: int
    threshold_percentile: float
    threshold_floor: float
    threshold: ThresholdConfig
    dynamic_k: DynamicKConfig
    feature_columns: list[str]
    cluster_weight: float
    temporal_weight: float
    rare_token_weight: float
    rule_weight: float
    top_k_cells: int
    cell_filtering: CellFilteringConfig
    smoothing_window: int
    alert_threshold_medium: float
    alert_threshold_high: float
    min_consecutive_alerts: int
    rules: RulesConfig
    evaluation: EvaluationConfig


def load_anomaly_config(
    config_path: str | Path,
    project_root: str | Path = SRC_ROOT,
    model_root: str | Path | None = None,
    result_root: str | Path | None = None,
    clusters_per_cell: int | None = None,
    threshold_percentile: float | None = None,
) -> AnomalyConfig:
    config_path = Path(config_path)
    project_root = Path(project_root).resolve()
    raw = copy_config(load_config(config_path))
    explicit_model = raw.get("model", {})
    explicit_model_keys = set(explicit_model) if isinstance(explicit_model, dict) else set()
    explicit_threshold = explicit_model.get("threshold", {}) if isinstance(explicit_model, dict) else {}
    explicit_threshold_keys = set(explicit_threshold) if isinstance(explicit_threshold, dict) else set()
    preset = _apply_config_preset(raw)

    model = raw.setdefault("model", {})
    model.setdefault("type", "minibatch_kmeans")
    model.setdefault("clusters_per_cell", 5)
    model.setdefault("min_samples_per_cell", 50)
    model.setdefault("batch_size", 1024)
    model.setdefault("max_iter", 200)
    model.setdefault("random_state", 10)
    model.setdefault("threshold_percentile", 99.0)
    model.setdefault("threshold_floor", 1.0e-9)
    threshold = model.setdefault("threshold", {})
    threshold.setdefault("strategy", str(get_nested(model, "threshold_strategy", default=threshold.get("strategy", "percentile"))))
    threshold.setdefault("percentile", model.get("threshold_percentile", 99.0))
    threshold.setdefault("sigma_k", 3.0)
    threshold.setdefault("adaptive_factor", 1.0)
    threshold.setdefault("min_samples_for_adaptive", model.get("min_samples_per_cell", 50))
    if "threshold_strategy" in explicit_model_keys:
        threshold["strategy"] = model["threshold_strategy"]
    elif "strategy" in explicit_threshold_keys:
        model["threshold_strategy"] = threshold["strategy"]
    if "threshold_percentile" in explicit_model_keys:
        threshold["percentile"] = model["threshold_percentile"]
    elif "percentile" in explicit_threshold_keys:
        model["threshold_percentile"] = threshold["percentile"]
    model["threshold_strategy"] = str(threshold["strategy"])
    model["threshold_percentile"] = float(threshold["percentile"])
    if clusters_per_cell is not None:
        model["clusters_per_cell"] = clusters_per_cell
    if threshold_percentile is not None:
        model["threshold_percentile"] = threshold_percentile
        threshold["percentile"] = threshold_percentile

    dynamic_k = model.setdefault("dynamic_k", {})
    dynamic_k.setdefault("enabled", False)
    dynamic_k.setdefault("min_k", model.get("clusters_per_cell", 5))
    dynamic_k.setdefault("max_k", model.get("clusters_per_cell", 5))
    dynamic_k.setdefault("selection_metric", "silhouette")
    dynamic_k.setdefault("sample_cap", 5000)

    rules = raw.setdefault("rules", {})
    rules.setdefault("enabled", False)
    rules.setdefault("output_root", "outputs/rules")
    rules.setdefault("model_dir", None)
    rules.setdefault("algorithm", "bounded_apriori")
    rules.setdefault("min_support", 0.01)
    rules.setdefault("min_confidence", 0.60)
    rules.setdefault("min_lift", 1.05)
    rules.setdefault("max_itemset_size", 3)
    rules.setdefault("max_rules", 200)
    rules.setdefault("include_cell_token", True)
    rules.setdefault("include_cluster_token", True)
    rules.setdefault("include_brightness_token", True)
    rules.setdefault("include_direction_token", False)
    rules.setdefault("rare_itemset_size", 3)
    rules.setdefault("rare_support_floor", 0.001)
    rules.setdefault("rare_score_cap", 1.0)
    rules.setdefault("weight_by", "confidence")

    scoring = raw.setdefault("scoring", {})
    rules_enabled = bool(get_nested(raw, "rules", "enabled", default=False))
    scoring.setdefault("feature_columns", list(DEFAULT_FEATURE_COLUMNS))
    scoring.setdefault("cluster_weight", 0.65 if rules_enabled else 0.80)
    scoring.setdefault("temporal_weight", 0.20)
    scoring.setdefault("rare_token_weight", 0.10 if rules_enabled else 0.0)
    scoring.setdefault("rule_weight", 0.05 if rules_enabled else 0.0)
    scoring.setdefault("top_k_cells", 5)
    scoring.setdefault("cell_filtering_mode", "top_k")
    scoring.setdefault("cell_score_threshold", 0.50)
    scoring.setdefault("smoothing_window", 5)
    scoring.setdefault("alert_threshold_medium", 0.70)
    scoring.setdefault("alert_threshold_high", 0.90)
    scoring.setdefault("min_consecutive_alerts", 3)

    evaluation = raw.setdefault("evaluation", {})
    evaluation.setdefault("output_root", "outputs/evaluation")
    evaluation.setdefault("label_source", "auto")
    evaluation.setdefault("score_columns", ["frame_score", "smoothed_frame_score"])
    evaluation.setdefault("baseline_preset", "baseline")
    evaluation.setdefault("improved_preset", "improved")
    evaluation.setdefault("precision_drop_tolerance", 0.15)
    evaluation.setdefault("fp_analysis_drop_threshold", 0.05)

    output = raw.setdefault("output", {})
    output.setdefault("root", "outputs/preprocessed")
    output.setdefault("model_root", "outputs/models")
    output.setdefault("result_root", "outputs/results")
    if model_root is not None:
        output["model_root"] = str(model_root)
    if result_root is not None:
        output["result_root"] = str(result_root)

    dataset = str(get_nested(raw, "data", "dataset"))
    preprocessed_root = resolve_path(str(get_nested(raw, "output", "root")), project_root)
    model_root_path = resolve_path(str(get_nested(raw, "output", "model_root")), project_root)
    result_root_path = resolve_path(str(get_nested(raw, "output", "result_root")), project_root)
    evaluation_output_root = resolve_path(str(get_nested(raw, "evaluation", "output_root")), project_root)
    rule_output_root = resolve_path(str(get_nested(raw, "rules", "output_root")), project_root)
    rule_model_dir_value = get_nested(raw, "rules", "model_dir", default=None)
    rule_model_dir = (
        resolve_path(str(rule_model_dir_value), project_root)
        if rule_model_dir_value not in {None, ""}
        else None
    )
    preprocessed_dir = preprocessed_root / dataset

    feature_columns = list(get_nested(raw, "scoring", "feature_columns", default=DEFAULT_FEATURE_COLUMNS))
    if not feature_columns or not all(isinstance(column, str) for column in feature_columns):
        raise ConfigError("scoring.feature_columns must be a non-empty list of strings")

    model_type = str(get_nested(raw, "model", "type"))
    if model_type != "minibatch_kmeans":
        raise ConfigError("SPEC 3 currently supports only model.type='minibatch_kmeans'")

    no_validation_mode = _bool_value(raw, "no_validation_mode")
    clusters = _positive_int(raw, "model", "clusters_per_cell")
    min_samples = _positive_int(raw, "model", "min_samples_per_cell")
    batch_size = _positive_int(raw, "model", "batch_size")
    max_iter = _positive_int(raw, "model", "max_iter")
    random_state = int(get_nested(raw, "model", "random_state", default=10))

    threshold_strategy = _choice(raw, "model.threshold.strategy", THRESHOLD_STRATEGIES)
    percentile = float(get_nested(raw, "model", "threshold_percentile", default=99.0))
    if percentile <= 0.0 or percentile > 100.0:
        raise ConfigError("model.threshold_percentile must be in the interval (0, 100]")
    threshold_percentile_value = float(get_nested(raw, "model", "threshold", "percentile", default=percentile))
    if threshold_percentile_value <= 0.0 or threshold_percentile_value > 100.0:
        raise ConfigError("model.threshold.percentile must be in the interval (0, 100]")
    if percentile != threshold_percentile_value:
        raise ConfigError("model.threshold_percentile and model.threshold.percentile must match")
    sigma_k = float(get_nested(raw, "model", "threshold", "sigma_k", default=3.0))
    if sigma_k <= 0.0:
        raise ConfigError("model.threshold.sigma_k must be positive")
    adaptive_factor = float(get_nested(raw, "model", "threshold", "adaptive_factor", default=1.0))
    if adaptive_factor <= 0.0:
        raise ConfigError("model.threshold.adaptive_factor must be positive")
    threshold_config = ThresholdConfig(
        strategy=threshold_strategy,
        percentile=threshold_percentile_value,
        sigma_k=sigma_k,
        adaptive_factor=adaptive_factor,
        min_samples_for_adaptive=_positive_int(raw, "model.threshold", "min_samples_for_adaptive"),
    )

    dynamic_min_k = _positive_int(raw, "model.dynamic_k", "min_k")
    dynamic_max_k = _positive_int(raw, "model.dynamic_k", "max_k")
    if dynamic_min_k > dynamic_max_k:
        raise ConfigError("model.dynamic_k.min_k must be less than or equal to model.dynamic_k.max_k")
    dynamic_config = DynamicKConfig(
        enabled=_bool_nested(raw, "model.dynamic_k.enabled", default=False),
        min_k=dynamic_min_k,
        max_k=dynamic_max_k,
        selection_metric=_choice(raw, "model.dynamic_k.selection_metric", DYNAMIC_K_METRICS),
        sample_cap=_positive_int(raw, "model.dynamic_k", "sample_cap"),
    )

    threshold_floor = float(get_nested(raw, "model", "threshold_floor", default=1.0e-9))
    if threshold_floor < 0.0:
        raise ConfigError("model.threshold_floor must be non-negative")

    cluster_weight = float(get_nested(raw, "scoring", "cluster_weight", default=0.80))
    temporal_weight = float(get_nested(raw, "scoring", "temporal_weight", default=0.20))
    rare_token_weight = float(get_nested(raw, "scoring", "rare_token_weight", default=0.0))
    rule_weight = float(get_nested(raw, "scoring", "rule_weight", default=0.0))
    if cluster_weight < 0.0 or temporal_weight < 0.0 or rare_token_weight < 0.0 or rule_weight < 0.0:
        raise ConfigError("scoring weights must be non-negative")

    medium = float(get_nested(raw, "scoring", "alert_threshold_medium", default=0.70))
    high = float(get_nested(raw, "scoring", "alert_threshold_high", default=0.90))
    if not 0.0 <= medium <= high <= 1.0:
        raise ConfigError("alert thresholds must satisfy 0 <= medium <= high <= 1")
    top_k_cells = _positive_int(raw, "scoring", "top_k_cells")
    cell_filtering = CellFilteringConfig(
        mode=_choice(raw, "scoring.cell_filtering_mode", CELL_FILTERING_MODES),
        top_k=top_k_cells,
        score_threshold=_probability(raw, "scoring", "cell_score_threshold", allow_zero=True),
    )

    algorithm = str(get_nested(raw, "rules", "algorithm", default="bounded_apriori"))
    if algorithm != "bounded_apriori":
        raise ConfigError("rules.algorithm currently supports only 'bounded_apriori'")
    min_support = _probability(raw, "rules", "min_support", allow_zero=False)
    min_confidence = _probability(raw, "rules", "min_confidence", allow_zero=False)
    min_lift = float(get_nested(raw, "rules", "min_lift", default=1.05))
    if min_lift <= 0.0:
        raise ConfigError("rules.min_lift must be positive")
    rare_support_floor = _probability(raw, "rules", "rare_support_floor", allow_zero=True)
    rare_score_cap = _probability(raw, "rules", "rare_score_cap", allow_zero=True)
    weight_by = _choice(raw, "rules.weight_by", RULE_WEIGHT_MODES)

    evaluation_config = EvaluationConfig(
        output_root=evaluation_output_root,
        label_source=str(get_nested(raw, "evaluation", "label_source", default="auto")),
        score_columns=_string_list(raw, "evaluation", "score_columns"),
        baseline_preset=_preset_name(str(get_nested(raw, "evaluation", "baseline_preset", default="baseline"))),
        improved_preset=_preset_name(str(get_nested(raw, "evaluation", "improved_preset", default="improved"))),
        precision_drop_tolerance=_probability(raw, "evaluation", "precision_drop_tolerance", allow_zero=True),
        fp_analysis_drop_threshold=_probability(raw, "evaluation", "fp_analysis_drop_threshold", allow_zero=True),
    )

    return AnomalyConfig(
        raw=raw,
        config_path=config_path,
        project_root=project_root,
        dataset=dataset,
        preprocessed_dir=preprocessed_dir,
        train_feature_path=preprocessed_dir / "features_train.csv",
        test_feature_path=preprocessed_dir / "features_test.csv",
        grid_path=preprocessed_dir / "grid.json",
        preprocess_stats_path=preprocessed_dir / "preprocess_stats.json",
        model_root=model_root_path,
        result_root=result_root_path,
        model_dir=model_root_path / dataset,
        result_dir=result_root_path / dataset,
        preset=preset,
        no_validation_mode=no_validation_mode,
        model_type=model_type,
        clusters_per_cell=clusters,
        min_samples_per_cell=min_samples,
        batch_size=batch_size,
        max_iter=max_iter,
        random_state=random_state,
        threshold_percentile=percentile,
        threshold_floor=threshold_floor,
        threshold=threshold_config,
        dynamic_k=dynamic_config,
        feature_columns=feature_columns,
        cluster_weight=cluster_weight,
        temporal_weight=temporal_weight,
        rare_token_weight=rare_token_weight,
        rule_weight=rule_weight,
        top_k_cells=top_k_cells,
        cell_filtering=cell_filtering,
        smoothing_window=_positive_int(raw, "scoring", "smoothing_window"),
        alert_threshold_medium=medium,
        alert_threshold_high=high,
        min_consecutive_alerts=_positive_int(raw, "scoring", "min_consecutive_alerts"),
        rules=RulesConfig(
            enabled=rules_enabled,
            output_root=rule_output_root,
            model_dir=rule_model_dir,
            algorithm=algorithm,
            min_support=min_support,
            min_confidence=min_confidence,
            min_lift=min_lift,
            max_itemset_size=_positive_int(raw, "rules", "max_itemset_size"),
            max_rules=_positive_int(raw, "rules", "max_rules"),
            include_cell_token=bool(get_nested(raw, "rules", "include_cell_token", default=True)),
            include_cluster_token=bool(get_nested(raw, "rules", "include_cluster_token", default=True)),
            include_brightness_token=bool(get_nested(raw, "rules", "include_brightness_token", default=True)),
            include_direction_token=bool(get_nested(raw, "rules", "include_direction_token", default=False)),
            rare_itemset_size=_positive_int(raw, "rules", "rare_itemset_size"),
            rare_support_floor=rare_support_floor,
            rare_score_cap=rare_score_cap,
            weight_by=weight_by,
        ),
        evaluation=evaluation_config,
    )


def _apply_config_preset(config: dict[str, Any]) -> str:
    preset = _preset_name(str(config.get("preset", "baseline")))
    _merge_defaults(config, CONFIG_PRESETS[preset])
    config["preset"] = preset
    return preset


def _merge_defaults(target: dict[str, Any], defaults: dict[str, Any]) -> None:
    for key, value in defaults.items():
        if isinstance(value, dict):
            nested = target.setdefault(key, {})
            if not isinstance(nested, dict):
                raise ConfigError(f"{key} must be a mapping when using config preset defaults")
            _merge_defaults(nested, value)
        else:
            target.setdefault(key, copy_config(value))


def _preset_name(value: str) -> str:
    normalized = value.lower()
    if normalized not in CONFIG_PRESETS:
        raise ConfigError(f"preset must be one of: {', '.join(sorted(CONFIG_PRESETS))}")
    return normalized


def _choice(config: dict[str, Any], dotted_key: str, allowed: set[str]) -> str:
    value: Any = config
    for key in dotted_key.split("."):
        value = value.get(key) if isinstance(value, dict) else None
    normalized = str(value).lower()
    if normalized not in allowed:
        raise ConfigError(f"{dotted_key} must be one of: {', '.join(sorted(allowed))}")
    return normalized


def _bool_value(config: dict[str, Any], key: str) -> bool:
    value = config.get(key, False)
    if not isinstance(value, bool):
        raise ConfigError(f"{key} must be a boolean")
    return value


def _bool_nested(config: dict[str, Any], dotted_key: str, default: bool) -> bool:
    value: Any = config
    for key in dotted_key.split("."):
        value = value.get(key) if isinstance(value, dict) else default
    if not isinstance(value, bool):
        raise ConfigError(f"{dotted_key} must be a boolean")
    return value


def _string_list(config: dict[str, Any], section: str, key: str) -> list[str]:
    raw_values = get_nested(config, section, key, default=[])
    if not isinstance(raw_values, list):
        raise ConfigError(f"{section}.{key} must be a non-empty list of strings")
    values = list(raw_values)
    if not values or not all(isinstance(value, str) for value in values):
        raise ConfigError(f"{section}.{key} must be a non-empty list of strings")
    return values


def _positive_int(config: dict[str, Any], section: str, key: str) -> int:
    current: Any = config
    for segment in section.split("."):
        if not isinstance(current, dict) or segment not in current:
            raise ConfigError(f"Missing config section: {section}")
        current = current[segment]
    if not isinstance(current, dict) or key not in current:
        raise ConfigError(f"Missing config value: {section}.{key}")
    value = int(get_nested(current, key))
    if value <= 0:
        raise ConfigError(f"{section}.{key} must be a positive integer")
    return value


def _probability(config: dict[str, Any], section: str, key: str, allow_zero: bool) -> float:
    value = float(get_nested(config, section, key))
    lower_ok = value >= 0.0 if allow_zero else value > 0.0
    if not lower_ok or value > 1.0:
        bound = "[0, 1]" if allow_zero else "(0, 1]"
        raise ConfigError(f"{section}.{key} must be in the interval {bound}")
    return value
