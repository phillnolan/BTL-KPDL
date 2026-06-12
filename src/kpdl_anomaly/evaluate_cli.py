from __future__ import annotations

import argparse
import json
from pathlib import Path

from kpdl_preprocess.config import resolve_path

from .config import load_anomaly_config
from .evaluation import LABEL_SOURCES, compare_evaluation_results, evaluate_results


SRC_ROOT = Path(__file__).resolve().parents[1]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Evaluate frame-level anomaly metrics for one pipeline result.")
    parser.add_argument("--config", required=True, help="Path to a YAML config file.")
    parser.add_argument(
        "--project-root",
        default=str(SRC_ROOT),
        help="Runtime root for resolving dataset/output paths. Defaults to the src directory.",
    )
    parser.add_argument("--results", default=None, help="Single result directory to evaluate.")
    parser.add_argument("--baseline-results", default=None, help="Baseline result directory for guardrail comparison.")
    parser.add_argument("--improved-results", default=None, help="Improved result directory for guardrail comparison.")
    parser.add_argument("--output-dir", default=None, help="Directory for evaluation artifacts.")
    parser.add_argument(
        "--score-columns",
        nargs="+",
        default=None,
        help="Frame score columns to evaluate. Defaults to evaluation.score_columns.",
    )
    parser.add_argument(
        "--label-source",
        choices=sorted(LABEL_SOURCES),
        default=None,
        help="Ground-truth source. Defaults to evaluation.label_source.",
    )
    parser.add_argument(
        "--guardrail-threshold",
        choices=["medium", "high"],
        default="medium",
        help="Threshold bucket used for recall/precision guardrail comparison.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    config = load_anomaly_config(config_path=args.config, project_root=args.project_root)
    output_dir = resolve_path(args.output_dir, config.project_root) if args.output_dir else None
    if args.baseline_results or args.improved_results:
        if not args.baseline_results or not args.improved_results:
            parser = build_parser()
            parser.error("--baseline-results and --improved-results must be provided together")
        summary = compare_evaluation_results(
            config,
            baseline_result_dir=resolve_path(args.baseline_results, config.project_root),
            improved_result_dir=resolve_path(args.improved_results, config.project_root),
            output_dir=output_dir,
            score_columns=args.score_columns,
            label_source=args.label_source,
            guardrail_threshold=args.guardrail_threshold,
        )
    else:
        result_dir = resolve_path(args.results, config.project_root) if args.results else config.result_dir
        summary = evaluate_results(
            config,
            result_dir=result_dir,
            output_dir=output_dir,
            score_columns=args.score_columns,
            label_source=args.label_source,
        )

    print(json.dumps(_public_summary(summary), indent=2, ensure_ascii=False))
    return 0


def _public_summary(summary: dict) -> dict:
    if "comparisons" in summary:
        return {
            "dataset": summary["dataset"],
            "output_dir": summary["output_dir"],
            "guardrail": summary["guardrail"],
            "comparisons": summary["comparisons"],
        }
    return {
        "dataset": summary["dataset"],
        "output_dir": summary["output_dir"],
        "frames": summary["frames"],
        "metrics": summary["metrics"],
    }
