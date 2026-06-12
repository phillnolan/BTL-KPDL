from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from matplotlib import pyplot as plt
from matplotlib.figure import Figure

from .schema import StageName


@dataclass(frozen=True)
class FigureRecord:
    figure: Figure
    title: str
    stage: StageName | str


class FigureSession:
    """Collect figures and show them once at the end of a visualization run."""

    def __init__(self, *, max_figures: int = 8) -> None:
        if max_figures <= 0:
            raise ValueError("max_figures must be positive")
        self.max_figures = max_figures
        self.records: list[FigureRecord] = []
        self.warnings: list[str] = []

    @property
    def figure_count(self) -> int:
        return len(self.records)

    @property
    def remaining_slots(self) -> int:
        return max(0, self.max_figures - len(self.records))

    def add_warning(self, message: str) -> None:
        if message:
            self.warnings.append(message)

    def add_figure(self, figure: Figure, *, title: str, stage: StageName | str) -> bool:
        if len(self.records) >= self.max_figures:
            self.add_warning(f"Skipped figure '{title}' because --max-figures={self.max_figures} was reached.")
            plt.close(figure)
            return False
        _set_figure_title(figure, title)
        self.records.append(FigureRecord(figure=figure, title=title, stage=stage))
        return True

    def new_figure(
        self,
        *,
        title: str,
        stage: StageName | str,
        figsize: tuple[float, float] = (8.0, 4.5),
    ) -> tuple[Figure, Any] | None:
        if len(self.records) >= self.max_figures:
            self.add_warning(f"Skipped figure '{title}' because --max-figures={self.max_figures} was reached.")
            return None
        figure, axes = plt.subplots(figsize=figsize)
        self.add_figure(figure, title=title, stage=stage)
        return figure, axes

    def show(self, *, block: bool = True) -> bool:
        if not self.records:
            return False
        plt.show(block=block)
        return True


def _set_figure_title(figure: Figure, title: str) -> None:
    if title:
        figure.suptitle(title)
    manager = getattr(getattr(figure, "canvas", None), "manager", None)
    set_window_title = getattr(manager, "set_window_title", None)
    if callable(set_window_title):
        set_window_title(title)
