from __future__ import annotations

from pathlib import Path

from .artifacts import ArtifactLocator
from .aggregators import aggregate_cells
from .figures import FigureSession
from .readers import iter_cell_scores, iter_feature_rows, iter_frame_labels, iter_frame_scores, read_json
from .schema import ArtifactPaths, StageName, VisualizationRequest, VisualizationRunResult
from . import evaluate_views, preprocess_views, rules_views, test_views, train_views


class VisualizationController:
    """Coordinate artifact lookup, stage routing, warnings, and final show."""

    def __init__(self, request: VisualizationRequest, *, project_root: str | Path | None = None) -> None:
        self.request = request
        self.locator = ArtifactLocator.from_config_path(request.config_path, project_root=project_root)

    def run(self, *, show: bool = True) -> VisualizationRunResult:
        paths = self.locator.resolve()
        session = FigureSession(max_figures=self.request.max_figures)
        if self.request.is_full_mode:
            self._run_full(paths, session)
        else:
            for stage in self.request.selected_stages:
                self._run_stage(stage, paths, session)
        if show:
            session.show(block=True)
        return VisualizationRunResult(
            selected_stages=self.request.selected_stages,
            figure_count=session.figure_count,
            warnings=tuple(session.warnings),
        )

    def _run_full(self, paths: ArtifactPaths, session: FigureSession) -> None:
        builders = (
            ("preprocess", self._run_preprocess_full),
            ("train", self._run_train_full),
            ("rules", self._run_rules_full),
            ("test", self._run_test_full),
            ("evaluate", self._run_evaluate_full),
        )
        for stage, builder in builders:
            if session.remaining_slots <= 0:
                session.add_warning(f"{stage}: skipped because --max-figures={session.max_figures} was reached.")
                continue
            missing = _missing_full_stage_files(paths, stage)
            if missing:
                missing_text = ", ".join(f"{name}={path}" for name, path in missing.items())
                session.add_warning(f"{stage}: skipped because missing artifact(s): {missing_text}")
                continue
            before = session.figure_count
            builder(paths, session)
            if session.figure_count == before:
                session.add_warning(f"{stage}: skipped because no figure could be built.")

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
        elif stage == "test":
            self._run_test(paths, session)
        elif stage == "evaluate":
            self._run_evaluate(paths, session)
        else:
            session.add_warning(f"{stage}: view builders are not implemented yet.")

    def _run_preprocess(self, paths: ArtifactPaths, session: FigureSession) -> None:
        stats = read_json(paths.preprocess_stats)
        grid = read_json(paths.grid)
        preprocess_views.add_split_stats_figure(session, dataset=paths.dataset, stats=stats)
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

    def _run_preprocess_full(self, paths: ArtifactPaths, session: FigureSession) -> None:
        stats = read_json(paths.preprocess_stats)
        preprocess_views.add_split_stats_figure(session, dataset=paths.dataset, stats=stats)

    def _run_train(self, paths: ArtifactPaths, session: FigureSession) -> None:
        manifest = read_json(paths.model_manifest)
        thresholds = read_json(paths.thresholds)
        calibration = read_json(paths.calibration_split, missing_ok=True) or {}
        train_views.add_selected_k_figure(session, dataset=paths.dataset, manifest=manifest)
        train_views.add_threshold_heatmap_figure(session, dataset=paths.dataset, thresholds=thresholds)
        train_views.add_model_status_figure(session, dataset=paths.dataset, manifest=manifest)
        train_views.add_calibration_summary_figure(session, dataset=paths.dataset, calibration=calibration)

    def _run_train_full(self, paths: ArtifactPaths, session: FigureSession) -> None:
        manifest = read_json(paths.model_manifest)
        thresholds = read_json(paths.thresholds)
        train_views.add_selected_k_figure(session, dataset=paths.dataset, manifest=manifest)
        if session.remaining_slots > 0:
            train_views.add_threshold_heatmap_figure(session, dataset=paths.dataset, thresholds=thresholds)

    def _run_rules(self, paths: ArtifactPaths, session: FigureSession) -> None:
        manifest = read_json(paths.rule_manifest)
        rules = read_json(paths.rules)
        token_stats = read_json(paths.token_stats)
        rules_views.add_top_rules_figure(session, dataset=paths.dataset, rules=rules)
        rules_views.add_rule_metric_scatter(session, dataset=paths.dataset, rules=rules)
        rules_views.add_token_frequency_figure(session, dataset=paths.dataset, token_stats=token_stats)
        rules_views.add_rule_summary_figure(session, dataset=paths.dataset, manifest=manifest)

    def _run_rules_full(self, paths: ArtifactPaths, session: FigureSession) -> None:
        rules = read_json(paths.rules)
        rules_views.add_top_rules_figure(session, dataset=paths.dataset, rules=rules)

    def _run_test(self, paths: ArtifactPaths, session: FigureSession) -> None:
        timeline = _collect_timeline(
            iter_frame_scores(paths.frame_scores),
            score_column=self.request.score_column,
            video_id=self.request.video_id,
        )
        test_views.add_timeline_figure(
            session,
            dataset=paths.dataset,
            timeline=timeline,
            score_column=self.request.score_column,
        )
        scoring_stats = read_json(paths.scoring_stats)
        test_views.add_severity_count_figure(session, dataset=paths.dataset, scoring_stats=scoring_stats)
        top_rows = _top_score_rows(iter_frame_scores(paths.frame_scores), score_column=self.request.score_column, limit=10)
        test_views.add_top_cells_figure(
            session,
            dataset=paths.dataset,
            top_rows=top_rows,
            score_column=self.request.score_column,
        )
        if session.figure_count < session.max_figures:
            cells = aggregate_cells(iter_cell_scores(paths.cell_scores), value_column="cell_score")
            test_views.add_cell_score_heatmap_figure(session, dataset=paths.dataset, cells=cells)

    def _run_test_full(self, paths: ArtifactPaths, session: FigureSession) -> None:
        timeline = _collect_timeline(
            iter_frame_scores(paths.frame_scores),
            score_column=self.request.score_column,
            video_id=self.request.video_id,
        )
        test_views.add_timeline_figure(
            session,
            dataset=paths.dataset,
            timeline=timeline,
            score_column=self.request.score_column,
        )

    def _run_evaluate(self, paths: ArtifactPaths, session: FigureSession) -> None:
        metrics = read_json(paths.metrics)
        labeled = _collect_labeled_scores(
            iter_frame_labels(paths.frame_labels, score_columns=(self.request.score_column,)),
            score_column=self.request.score_column,
        )
        evaluate_views.add_roc_pr_figure(
            session,
            dataset=paths.dataset,
            labeled_scores=labeled,
            score_column=self.request.score_column,
        )
        evaluate_views.add_confusion_matrix_figure(
            session,
            dataset=paths.dataset,
            metrics=metrics,
            score_column=self.request.score_column,
        )
        evaluate_views.add_score_distribution_figure(
            session,
            dataset=paths.dataset,
            labeled_scores=labeled,
            score_column=self.request.score_column,
        )
        if paths.fp_fn_analysis.exists():
            fp_fn = read_json(paths.fp_fn_analysis)
            evaluate_views.add_fp_fn_summary_figure(session, dataset=paths.dataset, fp_fn_analysis=fp_fn)
        else:
            evaluate_views.add_fp_fn_summary_from_metrics(
                session,
                dataset=paths.dataset,
                metrics=metrics,
                score_column=self.request.score_column,
            )

    def _run_evaluate_full(self, paths: ArtifactPaths, session: FigureSession) -> None:
        metrics = read_json(paths.metrics)
        labeled = _collect_labeled_scores(
            iter_frame_labels(paths.frame_labels, score_columns=(self.request.score_column,)),
            score_column=self.request.score_column,
        )
        evaluate_views.add_roc_pr_figure(
            session,
            dataset=paths.dataset,
            labeled_scores=labeled,
            score_column=self.request.score_column,
        )
        if session.remaining_slots > 0:
            evaluate_views.add_confusion_matrix_figure(
                session,
                dataset=paths.dataset,
                metrics=metrics,
                score_column=self.request.score_column,
            )
        if session.remaining_slots > 0:
            if paths.fp_fn_analysis.exists():
                fp_fn = read_json(paths.fp_fn_analysis)
                evaluate_views.add_fp_fn_summary_figure(session, dataset=paths.dataset, fp_fn_analysis=fp_fn)
            else:
                evaluate_views.add_fp_fn_summary_from_metrics(
                    session,
                    dataset=paths.dataset,
                    metrics=metrics,
                    score_column=self.request.score_column,
                )


def _missing_required_files(paths: ArtifactPaths, stage: StageName) -> dict[str, Path]:
    required = _required_stage_files(paths, stage)
    return {name: path for name, path in required.items() if not path.exists()}


def _required_stage_files(paths: ArtifactPaths, stage: StageName) -> dict[str, Path]:
    files = paths.stage_files(stage)
    if stage == "evaluate":
        return {name: files[name] for name in ("metrics", "frame_labels")}
    if stage == "test":
        return {name: files[name] for name in ("frame_scores", "cell_scores", "scoring_stats")}
    return files


def _missing_full_stage_files(paths: ArtifactPaths, stage: StageName | str) -> dict[str, Path]:
    required = _required_full_stage_files(paths, stage)
    return {name: path for name, path in required.items() if not path.exists()}


def _required_full_stage_files(paths: ArtifactPaths, stage: StageName | str) -> dict[str, Path]:
    files = paths.stage_files(stage)  # type: ignore[arg-type]
    if stage == "preprocess":
        return {name: files[name] for name in ("preprocess_stats", "grid")}
    if stage == "train":
        return {name: files[name] for name in ("model_manifest", "thresholds")}
    if stage == "rules":
        return {name: files[name] for name in ("rules",)}
    if stage == "test":
        return {name: files[name] for name in ("frame_scores",)}
    if stage == "evaluate":
        return {name: files[name] for name in ("metrics", "frame_labels")}
    return {}


def _collect_timeline(
    rows,
    *,
    score_column: str,
    video_id: str | None,
    max_points: int = 5000,
) -> dict[str, object]:
    selected_video = video_id
    frame_ids: list[int] = []
    scores: list[float] = []
    for row in rows:
        row_video = str(row.get("video_id", ""))
        if selected_video is None:
            selected_video = row_video
        if row_video != selected_video:
            if video_id is None and frame_ids:
                break
            continue
        score = _to_float(row.get(score_column))
        frame_id = _to_int(row.get("frame_id"))
        if score is None or frame_id is None:
            continue
        frame_ids.append(frame_id)
        scores.append(score)
        if len(frame_ids) >= max_points:
            break
    return {"video_id": selected_video, "frame_ids": frame_ids, "scores": scores}


def _top_score_rows(rows, *, score_column: str, limit: int) -> list[dict[str, object]]:
    from .aggregators import top_n_rows

    return top_n_rows(rows, score_column=score_column, n=limit)


def _collect_labeled_scores(rows, *, score_column: str) -> dict[str, list[float] | list[int]]:
    labels: list[int] = []
    scores: list[float] = []
    frame_ids: list[int] = []
    for row in rows:
        label = _to_int(row.get("label"))
        score = _to_float(row.get(score_column))
        frame_id = _to_int(row.get("frame_id"))
        if label is None or score is None:
            continue
        labels.append(1 if label else 0)
        scores.append(score)
        frame_ids.append(frame_id if frame_id is not None else len(frame_ids))
    return {"labels": labels, "scores": scores, "frame_ids": frame_ids}


def _to_float(value) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _to_int(value) -> int | None:
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return None
