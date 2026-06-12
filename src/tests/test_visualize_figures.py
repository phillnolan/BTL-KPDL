from __future__ import annotations

import matplotlib

matplotlib.use("Agg", force=True)

from matplotlib import pyplot as plt

from kpdl_visualize.figures import FigureSession


def test_figure_session_adds_titles_and_records() -> None:
    session = FigureSession(max_figures=2)
    figure = plt.figure()

    added = session.add_figure(figure, title="Demo title", stage="test")

    assert added is True
    assert session.figure_count == 1
    assert figure._suptitle.get_text() == "Demo title"
    plt.close(figure)


def test_figure_session_honors_max_figures() -> None:
    session = FigureSession(max_figures=1)

    first = session.add_figure(plt.figure(), title="First", stage="test")
    second = session.add_figure(plt.figure(), title="Second", stage="test")

    assert first is True
    assert second is False
    assert session.figure_count == 1
    assert "--max-figures=1" in session.warnings[0]
    plt.close("all")


def test_figure_session_show_calls_pyplot_once(monkeypatch) -> None:
    calls: list[bool] = []

    def fake_show(*, block: bool = True) -> None:
        calls.append(block)

    monkeypatch.setattr("kpdl_visualize.figures.plt.show", fake_show)
    session = FigureSession(max_figures=1)
    session.add_figure(plt.figure(), title="Shown", stage="test")

    shown = session.show(block=True)

    assert shown is True
    assert calls == [True]
    plt.close("all")
