from __future__ import annotations

from pathlib import Path

from .artifacts import ArtifactLocator
from .aggregators import aggregate_cells
from .figures import FigureSession
from .readers import iter_feature_rows, read_json
from .schema import ArtifactPaths, StageName, VisualizationRequest, VisualizationRunResult
from . import preprocess_views, rules_views, train_views


class VisualizationController:
    """Coordinate artifact lookup, stage routing, warnings, and final show."""

    def __init__(self, request: VisualizationRequest, *, project_root: str | Path | None = None) -> None:
        self.request = request
        self.locator = ArtifactLocator.from_config_path(request.config_path, project_root=project_root)

    def run(self, *, show: bool = True) -> VisualizationRunResult:
        paths = self.locator.resolve()
        session = FigureSession(max_figures=self.request.max_figures)
        for stage in self.request.selected_stages:
            self._run_stage(stage, paths, session)
        if show:
            session.show(block=True)
        return VisualizationRunResult(
            selected_stages=self.request.selected_stages,
            figure_count=session.figure_count,
            warnings=tuple(session.warnings),
        )

    def _run_stage(self, stage: StageName, paths: ArtifactPaths, session: FigureSession) -> None:
        missing = _missing_required_files(paths, stage)
        if missing:
            missing_text = ", ".join(f"{name}={path}" for name, path in missing.items())
            session.add_warning(f"{stage}: missing artifact(s): {missing_text}")
            return
        if stage == "preprocess":
            self._run_preprocess(paths, session)
        elif stage == "train":
            self._run_train(paths, session)
        elif stage == "rules":
            self._run_rules(paths, session)
        else:
            session.add_warning(f"{stage}: view builders are not implemented yet.")

    def _run_preprocess(self, paths: ArtifactPaths, session: FigureSession) -> None:
        stats = read_json(paths.preprocess_stats)
        grid = read_json(paths.grid)
        preprocess_views.add_split_stats_figure(session, dataset=paths.dataset, stats=stats)
        preprocess_views.add_grid_overview_figure(session, dataset=paths.dataset, grid=grid)
        if session.figure_count < session.max_figures:
            motion_cells = aggregate_cells(iter_feature_rows(paths.train_features), value_column="motion_density")
            preprocess_views.add_cell_heatmap_figure(
                session,
                dataset=paths.dataset,
                grid=grid,
                cells=motion_cells,
                title="Train motion density by cell",
                metric_label="motion density",
            )
        if session.figure_count < session.max_figures:
            brightness_cells = aggregate_cells(iter_feature_rows(paths.train_features), value_column="brightness_mean")
            preprocess_views.add_cell_heatmap_figure(
                session,
                dataset=paths.dataset,
                grid=grid,
                cells=brightness_cells,
                title="Train brightness by cell",
                metric_label="brightness mean",
            )

    def _run_train(self, paths: ArtifactPaths, session: FigureSession) -> None:
        manifest = read_json(paths.model_manifest)
        thresholds = read_json(paths.thresholds)
        calibration = read_json(paths.calibration_split, missing_ok=True) or {}
        train_views.add_selected_k_figure(session, dataset=paths.dataset, manifest=manifest)
        train_views.add_threshold_heatmap_figure(session, dataset=paths.dataset, thresholds=thresholds)
        train_views.add_model_status_figure(session, dataset=paths.dataset, manifest=manifest)
        train_views.add_calibration_summary_figure(session, dataset=paths.dataset, calibration=calibration)

    def _run_rules(self, paths: ArtifactPaths, session: FigureSession) -> None:
        manifest = read_json(paths.rule_manifest)
        rules = read_json(paths.rules)
        token_stats = read_json(paths.token_stats)
        rules_views.add_top_rules_figure(session, dataset=paths.dataset, rules=rules)
        rules_views.add_rule_metric_scatter(session, dataset=paths.dataset, rules=rules)
        rules_views.add_token_frequency_figure(session, dataset=paths.dataset, token_stats=token_stats)
        rules_views.add_rule_summary_figure(session, dataset=paths.dataset, manifest=manifest)


def _missing_required_files(paths: ArtifactPaths, stage: StageName) -> dict[str, Path]:
    required = paths.stage_files(stage)
    return {name: path for name, path in required.items() if not path.exists()}
