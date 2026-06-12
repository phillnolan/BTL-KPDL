from __future__ import annotations

from pathlib import Path

from .artifacts import ArtifactLocator
from .figures import FigureSession
from .schema import ArtifactPaths, StageName, VisualizationRequest, VisualizationRunResult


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
        session.add_warning(f"{stage}: view builders are not implemented yet.")


def _missing_required_files(paths: ArtifactPaths, stage: StageName) -> dict[str, Path]:
    required = paths.stage_files(stage)
    return {name: path for name, path in required.items() if not path.exists()}
