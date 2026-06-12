from __future__ import annotations

import argparse
from pathlib import Path
from typing import Sequence

from .controller import VisualizationController
from .schema import STAGES, VisualizationRequest


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Open interactive Matplotlib figures from existing KPDL pipeline artifacts.",
    )
    parser.add_argument(
        "--config",
        required=True,
        type=Path,
        help="Path to a dataset config YAML, for example configs/ucsd_ped2.yaml.",
    )
    target = parser.add_mutually_exclusive_group()
    target.add_argument(
        "--stage",
        choices=STAGES,
        help="Open figures for one pipeline stage.",
    )
    target.add_argument(
        "--mode",
        choices=("full",),
        help="Open the prioritized full-pipeline figure set.",
    )
    parser.add_argument(
        "--max-figures",
        type=_positive_int,
        default=8,
        help="Maximum number of figure windows to open.",
    )
    parser.add_argument(
        "--video-id",
        help="Optional video id for timeline-focused views.",
    )
    parser.add_argument(
        "--score-column",
        default="smoothed_frame_score",
        help="Score column to use for test/evaluate figures.",
    )
    return parser


def parse_args(argv: Sequence[str] | None = None) -> VisualizationRequest:
    namespace = build_parser().parse_args(argv)
    stage = namespace.stage
    mode = namespace.mode
    if stage is None and mode is None:
        mode = "full"
    return VisualizationRequest(
        config_path=namespace.config,
        stage=stage,
        mode=mode,
        max_figures=namespace.max_figures,
        video_id=namespace.video_id,
        score_column=namespace.score_column,
    )


def main(argv: Sequence[str] | None = None) -> int:
    request = parse_args(argv)
    controller = VisualizationController(request)
    result = controller.run(show=True)
    selected = "full" if request.is_full_mode else ", ".join(result.selected_stages)
    print(f"Prepared {result.figure_count} figure(s) for {selected}.")
    if result.warnings:
        print("Warnings / skipped stages:")
        for warning in result.warnings:
            print(f"- {warning}")
    return 0


def _positive_int(value: str) -> int:
    parsed = int(value)
    if parsed <= 0:
        raise argparse.ArgumentTypeError("value must be a positive integer")
    return parsed


if __name__ == "__main__":
    raise SystemExit(main())
