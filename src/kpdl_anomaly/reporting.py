from __future__ import annotations

import json
import shutil
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

from kpdl_preprocess.config import ConfigError, resolve_path
from kpdl_preprocess.utils import ensure_dir

from .config import AnomalyConfig, load_anomaly_config
from .io import read_json, write_json

REPORT_SCHEMA_VERSION = "spec_10.report.v1"
DEFAULT_CASE_LIMIT = 5
DEFAULT_CLUSTER_LIMIT = 12
DEFAULT_RULE_LIMIT = 10


@dataclass(frozen=True)
class ReportOptions:
    config_path: str | Path
    project_root: str | Path = "."
    analysis_dir: str | Path = "src/outputs/analysis/ucsd_ped2_smoke"
    results_dir: str | Path | None = None
    visualizations_dir: str | Path | None = None
    evaluation_dir: str | Path | None = None
    latex_dir: str | Path = "latex"
    dataset: str | None = None
    case_limit: int = DEFAULT_CASE_LIMIT
    artifact_label: str = ""
    no_copy_figures: bool = False
    sections_only: bool = False


def generate_report_artifacts(options: ReportOptions) -> dict[str, Any]:
    config = load_anomaly_config(options.config_path, project_root=options.project_root)
    dataset = options.dataset or config.dataset
    latex_dir = resolve_path(options.latex_dir, config.project_root)
    generated_dir = ensure_dir(latex_dir / "generated" / dataset)
    figures_dir = ensure_dir(latex_dir / "figures" / dataset)
    warnings: list[str] = []

    sources = _resolve_sources(config, options)
    analysis_payloads = _load_analysis_payloads(sources["analysis"], warnings)
    metrics = _read_optional_json(sources.get("evaluation"), "metrics.json", warnings)
    visualization_stats = _read_optional_json(sources.get("visualizations"), "visualization_stats.json", warnings)
    scoring_stats = _read_optional_json(sources.get("results"), "scoring_stats.json", warnings)

    figures = []
    if not options.sections_only:
        figures = _copy_case_figures(
            cases=analysis_payloads["casebook"].get("cases", []),
            project_root=config.project_root,
            latex_dir=latex_dir,
            figures_dir=figures_dir,
            dataset=dataset,
            case_limit=options.case_limit,
            no_copy=options.no_copy_figures,
            warnings=warnings,
        )

    tables = _write_tables(
        generated_dir=generated_dir,
        config=config,
        dataset=dataset,
        cluster_profiles=analysis_payloads["cluster_profiles"],
        rule_evidence=analysis_payloads["rule_evidence"],
        casebook=analysis_payloads["casebook"],
        metrics=metrics,
        visualization_stats=visualization_stats,
        scoring_stats=scoring_stats,
        figures=figures,
        case_limit=options.case_limit,
        warnings=warnings,
    )
    sections = _write_sections(
        latex_dir=latex_dir,
        dataset=dataset,
        generated_rel=_latex_rel(generated_dir, latex_dir),
        config=config,
        artifact_label=options.artifact_label,
        warnings=warnings,
    )

    manifest = _manifest(
        config=config,
        dataset=dataset,
        options=options,
        generated_dir=generated_dir,
        latex_dir=latex_dir,
        sources=sources,
        analysis_payloads=analysis_payloads,
        metrics=metrics,
        visualization_stats=visualization_stats,
        scoring_stats=scoring_stats,
        figures=figures,
        tables=tables,
        sections=sections,
        warnings=warnings,
    )
    manifest_path = generated_dir / "report_artifacts_manifest.json"
    write_json(manifest_path, manifest)
    return manifest


def _resolve_sources(config: AnomalyConfig, options: ReportOptions) -> dict[str, Path | None]:
    analysis = resolve_path(options.analysis_dir, config.project_root)
    results = resolve_path(options.results_dir, config.project_root) if options.results_dir else None
    visualizations = (
        resolve_path(options.visualizations_dir, config.project_root) if options.visualizations_dir else None
    )
    evaluation = resolve_path(options.evaluation_dir, config.project_root) if options.evaluation_dir else None
    return {
        "config": resolve_path(options.config_path, config.project_root),
        "analysis": analysis,
        "results": results,
        "visualizations": visualizations,
        "evaluation": evaluation,
    }


def _load_analysis_payloads(analysis_dir: Path | None, warnings: list[str]) -> dict[str, Any]:
    if analysis_dir is None:
        raise ConfigError("analysis_dir is required for SPEC 10 report generation")
    if not analysis_dir.exists():
        raise ConfigError(f"Analysis artifact directory not found: {analysis_dir}")

    cluster_profiles = _read_required_json(analysis_dir / "cluster_profiles.json")
    rule_evidence = _read_optional_json(analysis_dir, "rule_evidence_index.json", warnings, default=[])
    casebook = _read_required_json(analysis_dir / "alert_casebook.json")
    analysis_manifest = _read_optional_json(analysis_dir, "analysis_manifest.json", warnings, default={})
    return {
        "cluster_profiles": cluster_profiles,
        "rule_evidence": rule_evidence,
        "casebook": casebook,
        "analysis_manifest": analysis_manifest,
    }


def _read_required_json(path: Path) -> Any:
    if not path.exists():
        raise ConfigError(f"Required report artifact not found: {path}")
    return read_json(path)


def _read_optional_json(
    directory: Path | None,
    filename: str,
    warnings: list[str],
    default: Any | None = None,
) -> Any:
    if directory is None:
        return {} if default is None else default
    path = directory / filename
    if not path.exists():
        warnings.append(f"optional report artifact missing: {_display(path)}")
        return {} if default is None else default
    return read_json(path)


def _copy_case_figures(
    cases: list[Mapping[str, Any]],
    project_root: Path,
    latex_dir: Path,
    figures_dir: Path,
    dataset: str,
    case_limit: int,
    no_copy: bool,
    warnings: list[str],
) -> list[dict[str, Any]]:
    figure_records: list[dict[str, Any]] = []
    for index, case in enumerate(cases[: max(0, case_limit)], start=1):
        overlay = dict(case.get("overlay", {}))
        raw_source = overlay.get("image_path")
        if not raw_source:
            warnings.append(f"case {case.get('case_id')} has no overlay image")
            continue
        source = _resolve_artifact_path(raw_source, project_root)
        if not source.exists():
            warnings.append(f"case figure source not found: {_display(source)}")
            continue

        extension = source.suffix.lower() or ".png"
        target = figures_dir / f"case_{index:03d}_heatmap{extension}"
        if no_copy:
            latex_path = _latex_rel(source, latex_dir)
        else:
            shutil.copy2(source, target)
            latex_path = _latex_rel(target, latex_dir)
        figure_records.append(
            {
                "case_id": str(case.get("case_id", f"Case {index:03d}")),
                "video_id": str(case.get("video_id", "")),
                "frame_id": int(case.get("frame_id", 0)),
                "source": _display(source, project_root),
                "latex_path": _display(target if not no_copy else source, project_root),
                "relative_latex_path": latex_path,
                "dataset": dataset,
            }
        )
    return figure_records


def _write_tables(
    generated_dir: Path,
    config: AnomalyConfig,
    dataset: str,
    cluster_profiles: Mapping[str, Any],
    rule_evidence: list[Mapping[str, Any]],
    casebook: Mapping[str, Any],
    metrics: Mapping[str, Any],
    visualization_stats: Mapping[str, Any],
    scoring_stats: Mapping[str, Any],
    figures: list[Mapping[str, Any]],
    case_limit: int,
    warnings: list[str],
) -> list[str]:
    table_paths = {
        "pipeline_summary": generated_dir / "pipeline_summary.tex",
        "config_table": generated_dir / "config_table.tex",
        "metrics_table": generated_dir / "metrics_table.tex",
        "cluster_profile_table": generated_dir / "cluster_profile_table.tex",
        "rule_evidence_table": generated_dir / "rule_evidence_table.tex",
        "casebook_cases": generated_dir / "casebook_cases.tex",
    }
    _write_text(table_paths["pipeline_summary"], _pipeline_summary_tex(dataset, config, casebook, visualization_stats, scoring_stats))
    _write_text(table_paths["config_table"], _config_table_tex(config))
    _write_text(table_paths["metrics_table"], _metrics_table_tex(metrics))
    _write_text(table_paths["cluster_profile_table"], _cluster_profile_table_tex(cluster_profiles))
    _write_text(table_paths["rule_evidence_table"], _rule_evidence_table_tex(rule_evidence))
    _write_text(table_paths["casebook_cases"], _casebook_cases_tex(casebook, figures, case_limit, warnings))
    return [_display(path) for path in table_paths.values()]


def _write_sections(
    latex_dir: Path,
    dataset: str,
    generated_rel: str,
    config: AnomalyConfig,
    artifact_label: str,
    warnings: list[str],
) -> list[str]:
    sections_dir = ensure_dir(latex_dir / "sections")
    sections = {
        "background.tex": _background_section(),
        "system_design.tex": _system_design_section(generated_rel),
        "implementation.tex": _implementation_section(config),
        "experiments.tex": _experiments_section(dataset, generated_rel, artifact_label),
        "results_discussion.tex": _results_section(generated_rel),
        "conclusion.tex": _conclusion_section(warnings),
    }
    written: list[str] = []
    for filename, content in sections.items():
        path = sections_dir / filename
        _write_text(path, content)
        written.append(_display(path))
    return written


def _pipeline_summary_tex(
    dataset: str,
    config: AnomalyConfig,
    casebook: Mapping[str, Any],
    visualization_stats: Mapping[str, Any],
    scoring_stats: Mapping[str, Any],
) -> str:
    cases = list(casebook.get("cases", []))
    lines = [
        "% Generated by src/report.py; do not edit by hand.",
        "\\begin{itemize}",
        f"  \\item Dataset báo cáo: \\texttt{{{_tex(dataset)}}}.",
        f"  \\item Mô hình: MiniBatchKMeans theo từng cell, K={config.clusters_per_cell}, threshold percentile={config.threshold_percentile:.1f}.",
        f"  \\item Grid {config.raw.get('grid', {}).get('rows')}x{config.raw.get('grid', {}).get('cols')}, cube length {config.raw.get('cube', {}).get('length')}, stride {config.raw.get('cube', {}).get('stride')}.",
        f"  \\item Feature scoring gồm {len(config.feature_columns)} cột; chi tiết nằm trong bảng cấu hình.",
        f"  \\item Số case trong casebook: {len(cases)}.",
    ]
    if visualization_stats:
        lines.append(
            "  \\item Visualization đã ghi "
            f"{int(visualization_stats.get('num_images_written', 0))} ảnh và "
            f"{int(visualization_stats.get('num_videos_written', 0))} video overlay."
        )
    if scoring_stats:
        lines.append("  \\item Scoring artifact có file thống kê và kết quả frame/cell để tái lập case.")
    lines.extend(["\\end{itemize}", ""])
    return "\n".join(lines)


def _config_table_tex(config: AnomalyConfig) -> str:
    raw = config.raw
    rows = [
        ("Dataset", config.dataset),
        ("Input", _nested(raw, "video", "input_type")),
        ("Resize", f"{_nested(raw, 'video', 'resize_width')}x{_nested(raw, 'video', 'resize_height')}"),
        ("Grid", f"{_nested(raw, 'grid', 'rows')} rows x {_nested(raw, 'grid', 'cols')} cols"),
        ("Cube", f"length={_nested(raw, 'cube', 'length')}, stride={_nested(raw, 'cube', 'stride')}"),
        ("Motion feature", str(_nested(raw, "features", "motion_method"))),
        ("Feature columns", ", ".join(config.feature_columns)),
        ("Model", f"{config.model_type}, K={config.clusters_per_cell}, min_samples={config.min_samples_per_cell}"),
        ("Threshold", f"percentile={config.threshold_percentile:.1f}, floor={config.threshold_floor:g}"),
        (
            "Score weights",
            f"cluster={config.cluster_weight:.2f}, temporal={config.temporal_weight:.2f}, "
            f"rare={config.rare_token_weight:.2f}, rule={config.rule_weight:.2f}",
        ),
        (
            "Alert",
            f"medium={config.alert_threshold_medium:.2f}, high={config.alert_threshold_high:.2f}, "
            f"min consecutive={config.min_consecutive_alerts}",
        ),
        (
            "Rules",
            f"enabled={config.rules.enabled}, support={config.rules.min_support:.3f}, "
            f"confidence={config.rules.min_confidence:.2f}, lift={config.rules.min_lift:.2f}",
        ),
    ]
    return _two_column_longtable("Cấu hình pipeline dùng trong báo cáo.", rows)


def _metrics_table_tex(metrics: Mapping[str, Any]) -> str:
    metric_map = dict(metrics.get("metrics", {})) if isinstance(metrics, Mapping) else {}
    if not metric_map:
        return "\\textit{Chưa có artifact metric hoặc metric không nằm trong phạm vi báo cáo này.}\n"
    lines = [
        "% Generated by src/report.py; do not edit by hand.",
        "\\begin{longtable}{@{}p{0.17\\textwidth}p{0.12\\textwidth}p{0.11\\textwidth}p{0.11\\textwidth}p{0.11\\textwidth}p{0.12\\textwidth}@{}}",
        "\\caption{Metric sanity-check frame-level nếu có ground truth.}\\\\",
        "\\textbf{Score} & \\textbf{Frames} & \\textbf{ROC} & \\textbf{PR} & \\textbf{EER} & \\textbf{Best F1}\\\\",
        "\\hline",
        "\\endfirsthead",
        "\\textbf{Score} & \\textbf{Frames} & \\textbf{ROC} & \\textbf{PR} & \\textbf{EER} & \\textbf{Best F1}\\\\",
        "\\hline",
        "\\endhead",
    ]
    for name, values in metric_map.items():
        row = dict(values)
        lines.append(
            " & ".join(
                [
                    _mono_breakable(str(name)),
                    str(int(row.get("num_frames", 0))),
                    _fmt(row.get("roc_auc")),
                    _fmt(row.get("pr_auc")),
                    _fmt(row.get("eer")),
                    _fmt(row.get("best_f1")),
                ]
            )
            + "\\\\"
        )
    lines.extend(["\\end{longtable}", ""])
    return "\n".join(lines)


def _mono_breakable(value: Any) -> str:
    text = _tex(str(value)).replace(r"\_", r"\_\allowbreak{}")
    return f"\\texttt{{{text}}}"


def _cluster_profile_table_tex(cluster_profiles: Mapping[str, Any]) -> str:
    rows = _cluster_rows(cluster_profiles)[:DEFAULT_CLUSTER_LIMIT]
    if not rows:
        return "\\textit{Chưa có cluster profile để đưa vào báo cáo.}\n"
    lines = [
        "% Generated by src/report.py; do not edit by hand.",
        "\\begin{longtable}{@{}p{0.10\\textwidth}@{}p{0.07\\textwidth}@{}p{0.08\\textwidth}@{}p{0.10\\textwidth}@{}p{0.10\\textwidth}@{}p{0.33\\textwidth}@{}}",
        "\\caption{Một số cluster profile đại diện từ artifact phân tích.}\\\\",
        "\\textbf{Cell} & \\textbf{Cụm} & \\textbf{Supp.} & \\textbf{Motion} & \\textbf{D/B} & \\textbf{Ghi chú}\\\\",
        "\\hline",
        "\\endfirsthead",
        "\\textbf{Cell} & \\textbf{Cụm} & \\textbf{Supp.} & \\textbf{Motion} & \\textbf{D/B} & \\textbf{Ghi chú}\\\\",
        "\\hline",
        "\\endhead",
    ]
    for row in rows:
        tokens = dict(row.get("tokens", {}))
        lines.append(
            " & ".join(
                [
                    _mono(row["cell_id"]),
                    _mono(row["cluster_id"]),
                    _fmt(row.get("support")),
                    _tex(tokens.get("motion", "")),
                    _tex(", ".join(part for part in [tokens.get("density", ""), tokens.get("brightness", "")] if part)),
                    _tex(row.get("summary", "")),
                ]
            )
            + "\\\\"
        )
    lines.extend(["\\end{longtable}", ""])
    return "\n".join(lines)


def _rule_evidence_table_tex(rule_evidence: list[Mapping[str, Any]]) -> str:
    rows = [dict(rule) for rule in rule_evidence if not rule.get("is_context_only")][:DEFAULT_RULE_LIMIT]
    if not rows:
        return "\\textit{Chưa có rule evidence phù hợp để đưa vào báo cáo.}\n"
    lines = [
        "% Generated by src/report.py; do not edit by hand.",
        "\\begin{longtable}{@{}p{0.09\\textwidth}p{0.31\\textwidth}p{0.22\\textwidth}p{0.08\\textwidth}p{0.08\\textwidth}p{0.08\\textwidth}@{}}",
        "\\caption{Rule evidence rút gọn từ artifact association rules.}\\\\",
        "\\textbf{Rule} & \\textbf{Antecedent} & \\textbf{Consequent} & \\textbf{Supp.} & \\textbf{Conf.} & \\textbf{Lift}\\\\",
        "\\hline",
        "\\endfirsthead",
        "\\textbf{Rule} & \\textbf{Antecedent} & \\textbf{Consequent} & \\textbf{Supp.} & \\textbf{Conf.} & \\textbf{Lift}\\\\",
        "\\hline",
        "\\endhead",
    ]
    for row in rows:
        lines.append(
            " & ".join(
                [
                    _mono(row.get("rule_id", "")),
                    _tex(", ".join(str(item) for item in row.get("antecedent", []))),
                    _tex(", ".join(str(item) for item in row.get("consequent", []))),
                    _fmt(row.get("support")),
                    _fmt(row.get("confidence")),
                    _fmt(row.get("lift")),
                ]
            )
            + "\\\\"
        )
    lines.extend(["\\end{longtable}", ""])
    return "\n".join(lines)


def _casebook_cases_tex(
    casebook: Mapping[str, Any],
    figures: list[Mapping[str, Any]],
    case_limit: int,
    warnings: list[str],
) -> str:
    cases = list(casebook.get("cases", []))[: max(0, case_limit)]
    figure_by_case = {str(item.get("case_id")): dict(item) for item in figures}
    if not cases:
        return "\\textit{Chưa có casebook case để đưa vào báo cáo.}\n"
    lines = ["% Generated by src/report.py; do not edit by hand."]
    for index, case in enumerate(cases, start=1):
        case_id = str(case.get("case_id", f"Case {index:03d}"))
        score = dict(case.get("score", {}))
        figure = figure_by_case.get(case_id)
        lines.extend(
            [
                f"\\subsection{{{_tex(case_id)}: video {_tex(case.get('video_id', ''))}, frame {int(case.get('frame_id', 0))}}}",
                "",
                "\\begin{itemize}",
                f"  \\item Lựa chọn: {_mono(case.get('selection_type', ''))}.",
                f"  \\item Điểm frame đã làm mượt: {_fmt(score.get('smoothed_frame_score'))}; mức độ: {_mono(score.get('severity', ''))}.",
                f"  \\item Rà soát thủ công: {_mono('TBD')}.",
                "\\end{itemize}",
                "",
            ]
        )
        if figure:
            lines.extend(
                [
                    "\\begin{figure}[H]",
                    "\\centering",
                    f"\\includegraphics[width=0.82\\textwidth]{{{figure['relative_latex_path']}}}",
                    "\\caption{Heatmap/case artifact cho "
                    f"{_tex(case_id)}, video {_tex(case.get('video_id', ''))}, frame {int(case.get('frame_id', 0))}. "
                    f"Nguồn: {_tex(figure.get('source', ''))}.}}",
                    "\\end{figure}",
                    "",
                ]
            )
        else:
            warnings.append(f"case {case_id} has no figure included in LaTeX")
            lines.append("\\textit{Case này chưa có hình minh họa trong manifest.}\n")
        top_cells = list(case.get("top_cells", []))[:3]
        if top_cells:
            lines.extend(["Bằng chứng chính:", "", "\\begin{itemize}"])
            for cell in top_cells:
                profile = dict(cell.get("cluster_profile", {}))
                distance = dict(cell.get("cluster_distance", {}))
                reasons = list(cell.get("plain_language", []))
                lines.append(
                    "  \\item "
                    f"Cell {_mono(cell.get('cell_id', ''))}, nearest {_mono(cell.get('nearest_cluster', ''))}, "
                    f"score {_fmt(cell.get('cell_score'))}."
                )
                lines.append(
                    "  \\item "
                    f"Distance {_fmt(distance.get('distance'))}; threshold {_fmt(distance.get('threshold'))}. "
                    f"Normal pattern: {_tex(profile.get('summary', ''))}"
                )
                for reason in reasons[:2]:
                    lines.append(f"  \\item {_tex(reason)}")
            lines.extend(["\\end{itemize}", ""])
    return "\n".join(lines)


def _background_section() -> str:
    return r"""\chapter{Cơ sở lý thuyết và hướng tiếp cận}

\section{Bài toán phát hiện bất thường theo ngữ cảnh}

Video từ camera cố định thường có cấu trúc không gian ổn định: cùng một vùng ảnh lặp lại các kiểu chuyển động gần giống nhau theo thời gian. Báo cáo này vì vậy xem mỗi cell trong grid như một ngữ cảnh riêng, học mẫu hành vi bình thường từ dữ liệu train và gán điểm bất thường khi mẫu mới lệch khỏi mẫu đó.

\section{Phân cụm hành vi-không gian-thời gian}

Pipeline dùng spatio-temporal cube ngắn để gom thông tin nhiều frame liên tiếp. Feature motion, density, brightness và vị trí cell được đưa vào MiniBatchKMeans theo từng cell. Cách này giữ được tính giải thích: cluster C0 ở cell 09\_11 chỉ có ý nghĩa trong cell đó, không bị đồng nhất với cluster cùng tên ở cell khác.

\section{Token va association rule}

Feature liên tục được rời rạc hóa thành token như \texttt{motion=very\_fast}, \texttt{density=high}, \texttt{brightness=dark}, \texttt{cluster=C1}. Các token này tạo transaction cho association rule mining. Rule không được xem là bằng chứng duy nhất của bất thường; nó là lớp giải thích phụ trợ cho cluster distance và temporal change.

\section{Tài liệu tham khảo về tư duy xử lý nhanh}

Hướng tiếp cận chịu ảnh hưởng từ ý tưởng camera cố định có cấu trúc không gian-thời gian lặp lại. Báo cáo không đặt mục tiêu tái hiện một paper cụ thể, mà tập trung đóng gói pipeline hiện có và các artifact giải thích thành bằng chứng có thể kiểm tra lại.
"""


def _system_design_section(generated_rel: str) -> str:
    return rf"""\chapter{{Thiết kế hệ thống}}

\section{{Tổng quan pipeline}}

\begin{{figure}}[H]
\centering
\begin{{tikzpicture}}[
  node distance=1.0cm and 0.55cm,
  pipebox/.style={{draw, rounded corners=2pt, align=center, minimum width=2.7cm, minimum height=0.75cm}},
  arrow/.style={{-Latex, thick}}
]
\node[pipebox] (video) {{Video\\camera cố định}};
\node[pipebox, right=of video] (pre) {{Preprocess\\resize + gray}};
\node[pipebox, right=of pre] (cube) {{Grid/cube\\cell theo thời gian}};
\node[pipebox, below=of cube] (feat) {{Feature\\motion + brightness}};
\node[pipebox, left=of feat] (cluster) {{Per-cell\\KMeans}};
\node[pipebox, right=of feat] (token) {{Token/rule\\support + lift}};
\node[pipebox, below=of feat] (score) {{Scoring\\smooth + alert}};
\node[pipebox, below=of score] (report) {{Heatmap\\casebook + report}};
\draw[arrow] (video) -- (pre);
\draw[arrow] (pre) -- (cube);
\draw[arrow] (cube) -- (feat);
\draw[arrow] (feat) -- (cluster);
\draw[arrow] (feat) -- (token);
\draw[arrow] (cluster) |- (score);
\draw[arrow] (token) |- (score);
\draw[arrow] (score) -- (report);
\end{{tikzpicture}}
\caption{{Pipeline từ video đầu vào đến heatmap, casebook và artifact báo cáo.}}
\end{{figure}}

\section{{Cấu hình chính}}

\input{{{generated_rel}/config_table.tex}}

\section{{Tóm tắt artifact được dùng}}

\input{{{generated_rel}/pipeline_summary.tex}}
"""


def _implementation_section(config: AnomalyConfig) -> str:
    return r"""\chapter{Triển khai}

\section{Nguồn dữ liệu và tài liệu trích dẫn}

Phần triển khai dùng lại kế hoạch thu thập và tiền xử lý dữ liệu trong SPEC 1 của dự án, bản đã hoàn thiện ở commit \texttt{deff656}. SPEC 1 xác định hai nguồn dữ liệu chính: UCSD Pedestrian và CUHK Avenue; giữ nguyên chia tách train/test gốc; không trộn train và test khi tính thống kê; mỗi bản ghi feature phải truy vết được về dataset, split, video, frame, cube và cell.

Các trích dẫn dùng trong phần này:

\begin{enumerate}
  \item \textbf{[Spec1]} \textit{SPEC 1 - Kế hoạch tiền xử lý dữ liệu UCSD và CUHK Avenue}, commit \texttt{deff656}.
  \item \textbf{[UCSD2010]} V. Mahadevan, W. Li, V. Bhalodia, N. Vasconcelos, ``Anomaly Detection in Crowded Scenes'', CVPR 2010.
  \item \textbf{[Lu2013]} C. Lu, J. Shi, J. Jia, ``Abnormal Event Detection at 150 FPS in MATLAB'', ICCV 2013, DOI: 10.1109/ICCV.2013.338. File paper nằm ở root dự án: \texttt{Lu\_Abnormal\_Event\_Detection\_2013\_ICCV\_paper.pdf}.
  \item \textbf{[Lloyd1982]} S. Lloyd, ``Least Squares Quantization in PCM'', IEEE Transactions on Information Theory, 1982.
  \item \textbf{[Agrawal1993]} R. Agrawal, T. Imielinski, A. Swami, ``Mining Association Rules between Sets of Items in Large Databases'', SIGMOD 1993.
\end{enumerate}

\section{Thu thập dữ liệu}

Với mỗi video hoặc chuỗi frame, ký hiệu:

\begin{equation}
  V = \{I_t\}_{t=1}^{N},
\end{equation}

trong đó \(I_t\) là frame thứ \(t\), \(N\) là số frame đọc được. Theo SPEC 1, pipeline hỗ trợ hai dạng input:

\begin{itemize}
  \item \textbf{UCSD Ped1/Ped2}: mỗi thư mục \texttt{TrainXXX} hoặc \texttt{TestXXX} là một chuỗi frame \texttt{.tif}. Thư mục \texttt{*\_gt} chỉ dùng ở bước đánh giá, không dùng để trích feature đầu vào.
  \item \textbf{CUHK Avenue}: mỗi file \texttt{.avi} trong \texttt{training\_videos} hoặc \texttt{testing\_videos} là một video; FPS và kích thước gốc được đọc bằng OpenCV.
\end{itemize}

Với mỗi nguồn, pipeline tạo bản ghi nguồn:

\begin{equation}
  r_V = (\text{dataset}, \text{split}, \text{video\_id}, \text{source\_path}, \text{input\_type}).
\end{equation}

Trong đề tài này, training split được xem là dữ liệu normal để học mẫu bình thường; test split dùng để tính score, tạo heatmap, alert và casebook.

\section{Tiền xử lý frame}

Mỗi frame màu \(I_t\) được đưa về frame xám đã chuẩn hóa kích thước:

\begin{equation}
  G_t = \operatorname{Gray}(\operatorname{Resize}(I_t, W, H)).
\end{equation}

Với cấu hình UCSD Ped2 hiện tại, \(W=320\), \(H=240\). Nếu bật blur, frame được làm trơn nhẹ:

\begin{equation}
  \tilde{G}_t = K_\sigma * G_t,
\end{equation}

trong đó \(K_\sigma\) là Gaussian kernel, cấu hình đang dùng kernel \(3 \times 3\). Brightness normalization hiện tắt trong baseline để giữ đặc trưng dễ giải thích.

\section{Chia grid và tạo spatial-temporal cube}

Frame resize được chia thành \(R \times C\) cell cố định. Với cấu hình hiện tại:

\begin{equation}
  R=12,\quad C=16,\quad |\mathcal{C}| = R C = 192.
\end{equation}

Một cell tại hàng \(i\), cột \(j\) được ký hiệu \(c_{ij}\). Với frame \(320 \times 240\), mỗi cell xấp xỉ \(20 \times 20\) pixel. Cách chia theo vùng cố định này bám theo tư duy của Lu et al. [Lu2013]: xử lý các vùng không gian tương ứng qua thời gian, vì camera giám sát cố định thường có cấu trúc lặp lại theo vị trí.

Từ chuỗi frame, pipeline tạo cube bằng cửa sổ trượt độ dài \(T\), stride \(s\):

\begin{equation}
  Q_{u,ij} = \{\tilde{G}_{u}, \tilde{G}_{u+1}, \ldots, \tilde{G}_{u+T-1}\}\big|_{c_{ij}},
\end{equation}

với cấu hình hiện tại \(T=5\), \(s=1\). Số cube của một video dài \(N\) frame là:

\begin{equation}
  M = \left\lfloor \frac{N - T}{s} \right\rfloor + 1.
\end{equation}

\section{Trích xuất đặc trưng sau tiền xử lý}

Pipeline hiện tại dùng baseline frame differencing. Với một cube, độ lớn chuyển động giữa hai frame liên tiếp là:

\begin{equation}
  D_\tau(p) = \left|\tilde{G}_{\tau+1}(p) - \tilde{G}_{\tau}(p)\right|,\quad \tau=u,\ldots,u+T-2.
\end{equation}

Motion mask được tạo bởi ngưỡng \(\theta=15\):

\begin{equation}
  B_\tau(p) =
  \begin{cases}
    1, & D_\tau(p) > \theta,\\
    0, & D_\tau(p) \le \theta.
  \end{cases}
\end{equation}

Với cell \(c\), tập pixel trong cell là \(\Omega_c\), \(|\Omega_c|\) là số pixel. Các feature thực sự cần cho đề tài hiện tại gồm:

\begin{align}
  \operatorname{foreground\_ratio}(Q,c)
    &= \frac{1}{|\Omega_c|}\sum_{p\in\Omega_c}\mathbf{1}\left[\exists \tau: B_\tau(p)=1\right],\\
  \operatorname{motion\_density}(Q,c)
    &= \frac{1}{(T-1)|\Omega_c|}\sum_{\tau=u}^{u+T-2}\sum_{p\in\Omega_c}B_\tau(p),\\
  \mu_m(Q,c)
    &= \frac{1}{(T-1)|\Omega_c|}\sum_{\tau=u}^{u+T-2}\sum_{p\in\Omega_c}D_\tau(p),\\
  \sigma_m(Q,c)
    &= \sqrt{\frac{1}{(T-1)|\Omega_c|}\sum_{\tau,p}\left(D_\tau(p)-\mu_m(Q,c)\right)^2},\\
  \mu_b(Q,c)
    &= \frac{1}{|\Omega_c|}\sum_{p\in\Omega_c}\tilde{G}_{u+\lfloor T/2\rfloor}(p),\\
  \Delta_b(Q,c)
    &= \frac{1}{|\Omega_c|}\sum_{p\in\Omega_c}\tilde{G}_{u+T-1}(p)
       - \frac{1}{|\Omega_c|}\sum_{p\in\Omega_c}\tilde{G}_{u}(p).
\end{align}

Vector feature dùng cho phân cụm và scoring là:

\begin{equation}
  x_{Q,c} =
  [\operatorname{foreground\_ratio},\ \mu_m,\ \sigma_m,\ \operatorname{motion\_density},\ \mu_b,\ \Delta_b]^\top.
\end{equation}

Các cột định danh không phải feature học máy, nhưng bắt buộc để truy vết, tổng hợp frame-level score và vẽ heatmap:

\begin{itemize}
  \item \texttt{dataset}, \texttt{split}, \texttt{video\_id}, \texttt{cube\_id}, \texttt{center\_frame\_id}.
  \item \texttt{cell\_id}, \texttt{cell\_row}, \texttt{cell\_col}.
\end{itemize}

Sau tiền xử lý, chỉ các artifact sau thật sự cần cho đề tài:

\begin{itemize}
  \item \texttt{features\_train.csv}: feature normal để train scaler, KMeans, token bins và luật.
  \item \texttt{features\_test.csv}: feature để scoring, sinh frame score, alert và giải thích.
  \item \texttt{grid.json}: mapping từ \texttt{cell\_id} sang tọa độ pixel, cần để vẽ heatmap.
  \item \texttt{frames\_manifest.csv}: truy vết \texttt{frame\_id}, source path, kích thước gốc/resize.
  \item \texttt{videos\_manifest.csv}: thống kê video/sequence, FPS và số frame đọc được.
  \item \texttt{preprocess\_stats.json}: kiểm tra số frame, số cube, số dòng feature và lỗi đọc video.
\end{itemize}

\section{Phân cụm hành vi bình thường theo từng cell}

Với mỗi cell \(c\), tập feature train là:

\begin{equation}
  \mathcal{X}_c = \{x_{1,c}, x_{2,c}, \ldots, x_{n_c,c}\}.
\end{equation}

Pipeline chuẩn hóa riêng từng cell:

\begin{equation}
  z_{i,c} = \frac{x_{i,c} - \mu_c}{\sigma_c + \epsilon}.
\end{equation}

Mỗi cell được train MiniBatchKMeans với \(K=5\) nếu đủ mẫu:

\begin{equation}
  \min_{\{\mu_{k,c}\}_{k=1}^{K}} \sum_{i=1}^{n_c}\min_{1\le k\le K}\left\|z_{i,c}-\mu_{k,c}\right\|_2^2.
\end{equation}

Với một mẫu test \(x_{t,c}\):

\begin{align}
  z_{t,c} &= \frac{x_{t,c}-\mu_c}{\sigma_c+\epsilon},\\
  k^*(t,c) &= \arg\min_k \left\|z_{t,c}-\mu_{k,c}\right\|_2,\\
  d_{t,c} &= \min_k \left\|z_{t,c}-\mu_{k,c}\right\|_2.
\end{align}

Ngưỡng normal của cell là percentile 99 của khoảng cách train:

\begin{equation}
  \tau_c = \operatorname{Percentile}_{99}\left(\{d_{i,c}^{train}\}_{i=1}^{n_c}\right).
\end{equation}

Cluster-distance score được chuẩn hóa về \([0,1]\):

\begin{equation}
  s_{\text{cluster}}(t,c) =
  \min\left(\frac{d_{t,c}}{\tau_c}, 2\right)\cdot \frac{1}{2}.
\end{equation}

\section{Token hóa và khai phá luật kết hợp}

Từ feature liên tục, pipeline tạo token rời rạc. Một transaction có dạng:

\begin{equation}
  \mathcal{T}_{t,c} =
  \{\texttt{cell=09\_05},\ \texttt{motion=fast},\ \texttt{density=high},\ \texttt{brightness=bright},\ \texttt{cluster=C2}\}.
\end{equation}

Với một itemset \(A\), support được tính trên tập transaction train \(\mathcal{D}\):

\begin{equation}
  \operatorname{supp}(A)=\frac{|\{\mathcal{T}\in\mathcal{D}: A\subseteq\mathcal{T}\}|}{|\mathcal{D}|}.
\end{equation}

Với luật \(A\Rightarrow B\):

\begin{align}
  \operatorname{conf}(A\Rightarrow B) &= \frac{\operatorname{supp}(A\cup B)}{\operatorname{supp}(A)},\\
  \operatorname{lift}(A\Rightarrow B) &= \frac{\operatorname{conf}(A\Rightarrow B)}{\operatorname{supp}(B)}.
\end{align}

Luật được giữ lại khi:

\begin{equation}
  \operatorname{supp}\ge 0.01,\quad
  \operatorname{conf}\ge 0.60,\quad
  \operatorname{lift}\ge 1.05.
\end{equation}

\section{Điểm bất thường, smoothing và alert}

Rare-token score:

\begin{equation}
  s_{\text{rare}}(A) = 1 - \min\left(\frac{\operatorname{supp}(A)}{\operatorname{min\_support}}, 1\right).
\end{equation}

Rule-violation score:

\begin{equation}
  s_{\text{rule}} = \operatorname{conf}(A\Rightarrow B)\cdot
  \min\left(\frac{\operatorname{lift}(A\Rightarrow B)}{2}, 1\right).
\end{equation}

Điểm thay đổi theo thời gian:

\begin{equation}
  s_{\text{temp}}(t,c)=
  \left|s_{\text{cluster}}(t,c)-s_{\text{cluster}}(t-1,c)\right|.
\end{equation}

Cell score cuối cùng:

\begin{equation}
  s_{\text{cell}}(t,c)=
  0.65s_{\text{cluster}}(t,c)
  +0.20s_{\text{temp}}(t,c)
  +0.10s_{\text{rare}}(t,c)
  +0.05s_{\text{rule}}(t,c).
\end{equation}

Nếu rule artifact không sẵn sàng:

\begin{equation}
  s_{\text{cell}}(t,c)=0.80s_{\text{cluster}}(t,c)+0.20s_{\text{temp}}(t,c).
\end{equation}

Frame score dùng trung bình top-\(K\) cell có score cao nhất, với \(K=5\):

\begin{equation}
  s_{\text{frame}}(t)=\frac{1}{K}\sum_{c\in \operatorname{TopK}(t)}s_{\text{cell}}(t,c).
\end{equation}

Sau đó làm mượt bằng moving average cửa sổ \(w=5\):

\begin{equation}
  \bar{s}_{\text{frame}}(t)=
  \frac{1}{|\mathcal{W}_t|}\sum_{\tau\in \mathcal{W}_t}s_{\text{frame}}(\tau).
\end{equation}

Alert chỉ được gán khi \(\bar{s}_{\text{frame}}\) vượt ngưỡng trong ít nhất 3 frame liên tiếp. Cấu hình hiện tại dùng ngưỡng medium \(0.68216773\) và high \(0.90\).

\section{Artifact sau các bước học và suy luận}

Sau khi tiền xử lý và học xong, các artifact thực sự cần cho báo cáo gồm:

\begin{itemize}
  \item \texttt{outputs/models/<dataset>/}: scaler theo cell, KMeans theo cell, threshold distance, manifest.
  \item \texttt{outputs/rules/<dataset>/}: token bins, frequent itemsets, association rules và rule manifest.
  \item \path{outputs/results/<dataset>/cell_scores.csv}\\
  Score từng cell/cube, cụm gần nhất, distance, token/rule score.
  \item \path{outputs/results/<dataset>/frame_scores.csv}\\
  Frame score, smoothed score, severity, top cells.
  \item \path{outputs/results/<dataset>/alerts.json}\\
  Các đoạn cảnh báo đã qua điều kiện liên tiếp.
  \item \texttt{outputs/visualizations/<dataset>/}: heatmap/top frame/alert peak dùng trong báo cáo.
  \item \texttt{outputs/analysis/<dataset>/}: cluster profile, rule evidence và casebook để giải thích alert.
\end{itemize}
""".replace("__DATASET__", _tex(config.dataset))


def _experiments_section(dataset: str, generated_rel: str, artifact_label: str) -> str:
    label_text = artifact_label or "artifact hiện có"
    return rf"""\chapter{{Thực nghiệm và artifact}}

\section{{Dataset và phạm vi chạy}}

Báo cáo sử dụng dataset \texttt{{{_tex(dataset)}}} với nhãn artifact \texttt{{{_tex(label_text)}}}. Nếu artifact được gắn nhãn smoke, các con số chỉ nên đọc như sanity check và ví dụ minh họa pipeline, không phải kết luận benchmark.

\section{{Artifact đầu vào}}

Nguồn chính gồm config YAML, kết quả scoring \texttt{{frame\_scores.csv}} và \texttt{{cell\_scores.csv}}, heatmap trong \texttt{{visualization\_index.json}}, cluster profile, rule evidence và alert casebook từ SPEC 9.

\section{{Metric sanity-check}}

\input{{{generated_rel}/metrics_table.tex}}
"""


def _results_section(generated_rel: str) -> str:
    return rf"""\chapter{{Kết quả định tính và thảo luận}}

\section{{Cluster profile rút gọn}}

\input{{{generated_rel}/cluster_profile_table.tex}}

\section{{Rule evidence rút gọn}}

\input{{{generated_rel}/rule_evidence_table.tex}}

\section{{Case heatmap và giải thích}}

\input{{{generated_rel}/casebook_cases.tex}}

\section{{Thảo luận}}

Bảng và hình trên cho thấy pipeline có thể nối ba loại bằng chứng: cell score/cluster distance, token hiếm và rule violation. Rule evidence giúp giải thích ngữ cảnh của alert, nhưng không được dùng một mình để kết luận bất thường. Khi manual review chưa được điền, các case chỉ nên xem là ví dụ định tính cần người xem xác nhận.
"""


def _conclusion_section(warnings: list[str]) -> str:
    warning_text = (
        "\\section{Cảnh báo khi đọc báo cáo}\n\n"
        + "\\begin{itemize}\n"
        + "\n".join(f"  \\item {_tex(warning)}." for warning in warnings[:8])
        + "\n\\end{itemize}\n"
        if warnings
        else ""
    )
    return rf"""\chapter{{Kết luận và hướng phát triển}}

\section{{Mức đã hoàn thành}}

Pipeline hiện tại đã có các thành phần chính theo PRD: tiền xử lý video, chia grid/cube, feature motion/brightness, phân cụm MiniBatchKMeans theo cell, token/rule, scoring, smoothing, heatmap và casebook giải thích. SPEC 10 đóng gói các artifact này thành section LaTeX, bảng tóm tắt, hình minh họa và manifest để tái lập.

\section{{Hạn chế}}

\begin{{itemize}}
  \item Grid hiện tại chưa phải zone ngữ nghĩa do người dùng vẽ.
  \item Rule support có thể thấp và chỉ nên đọc như tín hiệu giải thích phụ.
  \item Smoke artifact không thay thế cho đánh giá benchmark đầy đủ.
  \item Manual review trong casebook vẫn để \texttt{{TBD}}, nên không gán nhãn true positive/false positive trong báo cáo chính.
\end{{itemize}}

{warning_text}
\section{{Hướng phát triển}}

Hướng tiếp theo là review thủ công một tập case tiêu biểu, bổ sung zone ngữ nghĩa, thử object detector nhẹ khi cần phân biệt người/xe, và mở rộng báo cáo bằng phụ lục tái lập pipeline khi artifact production đầy đủ hơn.
"""


def _manifest(
    config: AnomalyConfig,
    dataset: str,
    options: ReportOptions,
    generated_dir: Path,
    latex_dir: Path,
    sources: Mapping[str, Path | None],
    analysis_payloads: Mapping[str, Any],
    metrics: Mapping[str, Any],
    visualization_stats: Mapping[str, Any],
    scoring_stats: Mapping[str, Any],
    figures: list[Mapping[str, Any]],
    tables: list[str],
    sections: list[str],
    warnings: list[str],
) -> dict[str, Any]:
    cluster_profiles = dict(analysis_payloads["cluster_profiles"])
    casebook = dict(analysis_payloads["casebook"])
    rule_evidence = list(analysis_payloads["rule_evidence"])
    return {
        "schema_version": REPORT_SCHEMA_VERSION,
        "dataset": dataset,
        "artifact_label": options.artifact_label,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "sources": {key: _display(value, config.project_root) if value is not None else None for key, value in sources.items()},
        "outputs": {
            "generated_dir": _display(generated_dir, config.project_root),
            "latex_dir": _display(latex_dir, config.project_root),
            "manifest": _display(generated_dir / "report_artifacts_manifest.json", config.project_root),
        },
        "figures": list(figures),
        "tables": tables,
        "sections": sections,
        "counts": {
            "cluster_profile_cells": int(cluster_profiles.get("num_cells", 0)),
            "cluster_profiles": int(cluster_profiles.get("num_clusters", 0)),
            "rule_evidence": len(rule_evidence),
            "cases": len(casebook.get("cases", [])),
            "figures": len(figures),
            "metric_score_columns": len(dict(metrics.get("metrics", {}))) if isinstance(metrics, Mapping) else 0,
            "visualization_images": int(visualization_stats.get("num_images_written", 0)) if visualization_stats else 0,
            "scoring_stats_available": bool(scoring_stats),
        },
        "warnings": _dedupe(warnings),
    }


def _two_column_longtable(caption: str, rows: list[tuple[str, Any]]) -> str:
    lines = [
        "% Generated by src/report.py; do not edit by hand.",
        "\\begin{longtable}{p{0.28\\textwidth}p{0.62\\textwidth}}",
        f"\\caption{{{_tex(caption)}}}\\\\",
        "\\textbf{Mục} & \\textbf{Giá trị}\\\\",
        "\\hline",
        "\\endfirsthead",
        "\\textbf{Mục} & \\textbf{Giá trị}\\\\",
        "\\hline",
        "\\endhead",
    ]
    for key, value in rows:
        lines.append(f"{_tex(key)} & {_tex(value)}\\\\")
    lines.extend(["\\end{longtable}", ""])
    return "\n".join(lines)


def _cluster_rows(cluster_profiles: Mapping[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for cell in cluster_profiles.get("cells", []):
        for cluster in cell.get("clusters", []):
            rows.append(
                {
                    "cell_id": str(cell.get("cell_id", "")),
                    "cluster_id": str(cluster.get("cluster_id", "")),
                    "support": _float_or_none(cluster.get("support")),
                    "tokens": dict(cluster.get("token_summary", {})),
                    "summary": str(cluster.get("summary", "")),
                }
            )
    rows.sort(key=lambda row: (-(row["support"] or 0.0), row["cell_id"], row["cluster_id"]))
    return rows


def _resolve_artifact_path(path_value: str | Path, project_root: Path) -> Path:
    path = Path(path_value)
    return path if path.is_absolute() else project_root / path


def _latex_rel(path: str | Path, latex_dir: str | Path) -> str:
    target = Path(path).resolve()
    base = Path(latex_dir).resolve()
    try:
        return str(target.relative_to(base)).replace("\\", "/")
    except ValueError:
        return str(Path("..") / target.relative_to(base.parent)).replace("\\", "/")


def _write_text(path: Path, content: str) -> None:
    path.write_text(content.rstrip() + "\n", encoding="utf-8")


def _nested(raw: Mapping[str, Any], section: str, key: str) -> Any:
    value = raw.get(section, {})
    if isinstance(value, Mapping):
        return value.get(key, "")
    return ""


def _tex(value: Any) -> str:
    text = str(value)
    replacements = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
    }
    return "".join(replacements.get(char, char) for char in text)


def _mono(value: Any) -> str:
    return f"\\texttt{{{_tex(value)}}}"


def _fmt(raw: Any) -> str:
    value = _float_or_none(raw)
    if value is None:
        return ""
    return f"{value:.4f}"


def _float_or_none(raw: Any) -> float | None:
    try:
        value = float(raw)
    except (TypeError, ValueError):
        return None
    if value != value or value in {float("inf"), float("-inf")}:
        return None
    return value


def _display(path: str | Path | None, root: str | Path | None = None) -> str:
    if path is None:
        return ""
    path_obj = Path(path)
    if root is not None:
        try:
            return str(path_obj.resolve().relative_to(Path(root).resolve())).replace("\\", "/")
        except ValueError:
            pass
    return str(path_obj).replace("\\", "/")


def _dedupe(items: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for item in items:
        if item in seen:
            continue
        seen.add(item)
        result.append(item)
    return result
