from __future__ import annotations

import pytest

from kpdl_visualize import cli
from kpdl_visualize.cli import parse_args
from kpdl_visualize.schema import VisualizationRunResult


def test_parse_stage_request() -> None:
    request = parse_args(
        [
            "--config",
            "configs/ucsd_ped2.yaml",
            "--stage",
            "evaluate",
            "--max-figures",
            "4",
            "--video-id",
            "Test001",
            "--score-column",
            "frame_score",
        ]
    )

    assert request.stage == "evaluate"
    assert request.mode is None
    assert request.max_figures == 4
    assert request.video_id == "Test001"
    assert request.score_column == "frame_score"


def test_parse_defaults_to_full_mode() -> None:
    request = parse_args(["--config", "configs/ucsd_ped2.yaml"])

    assert request.stage is None
    assert request.mode == "full"
    assert request.selected_stages == ("preprocess", "train", "rules", "test", "evaluate")


def test_stage_and_mode_are_mutually_exclusive() -> None:
    with pytest.raises(SystemExit):
        parse_args(["--config", "configs/ucsd_ped2.yaml", "--stage", "test", "--mode", "full"])


def test_max_figures_must_be_positive() -> None:
    with pytest.raises(SystemExit):
        parse_args(["--config", "configs/ucsd_ped2.yaml", "--max-figures", "0"])


def test_main_runs_controller(monkeypatch, capsys) -> None:
    captured = {}

    class DummyController:
        def __init__(self, request):
            captured["request"] = request

        def run(self, *, show: bool = True) -> VisualizationRunResult:
            captured["show"] = show
            return VisualizationRunResult(
                selected_stages=("test",),
                figure_count=1,
                warnings=("demo warning",),
            )

    monkeypatch.setattr(cli, "VisualizationController", DummyController)

    exit_code = cli.main(["--config", "configs/ucsd_ped2.yaml", "--stage", "test"])

    assert exit_code == 0
    assert captured["request"].stage == "test"
    assert captured["show"] is True
    output = capsys.readouterr().out
    assert "Prepared 1 figure(s)" in output
    assert "demo warning" in output
