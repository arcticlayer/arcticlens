"""Orchestrator: read -> compute -> rules -> report."""

from __future__ import annotations

import gzip
import io
import logging
import tarfile
from dataclasses import dataclass, field
from pathlib import Path

from arcticlens_core.io import detect_delimiter, detect_format, FileFormat
from arcticlens_core.models import (
    CompareResult,
    DataQualityNote,
    LabelDelta,
    LabelMetrics,
    OverallMetrics,
    Report,
)
from arcticlens_core.rules import evaluate_rules
from arcticlens_core.stats import compute_aggregates, compute_throughput

from arcticlens_jtl.config.schema import JTLConfig
from arcticlens_jtl.jtl_reader import ColumnMapping, map_columns, parse_row

logger = logging.getLogger("arcticlens")


@dataclass
class LabelAccumulator:
    """Accumulates data for one label during streaming."""

    elapsed_values: list[float] = field(default_factory=list)
    timestamps: list[float] = field(default_factory=list)
    bytes_values: list[int] = field(default_factory=list)
    error_count: int = 0
    count: int = 0


def _open_stream(file_path: Path) -> io.TextIOBase:
    """Open a file for streaming based on format."""
    fmt = detect_format(file_path)

    if fmt == FileFormat.GZIP_CSV:
        return io.TextIOWrapper(gzip.open(file_path, "rb"), encoding="utf-8")

    if fmt == FileFormat.TAR_GZ:
        tar = tarfile.open(file_path, "r:gz")
        for member in tar:
            if member.isfile() and member.name.endswith((".csv", ".jtl")):
                f = tar.extractfile(member)
                if f is not None:
                    return io.TextIOWrapper(f, encoding="utf-8")
        tar.close()
        raise ValueError(f"No CSV/JTL found in tar archive: {file_path}")

    return open(file_path, encoding="utf-8")


def _read_and_accumulate(
    file_path: Path,
    config: JTLConfig,
) -> tuple[dict[str, LabelAccumulator], ColumnMapping, list[DataQualityNote]]:
    """Pass 1: Stream the file and accumulate per-label data."""
    quality_notes: list[DataQualityNote] = []
    raw_stream = _open_stream(file_path)

    try:
        first_line = raw_stream.readline().strip()
        delimiter = config.input.delimiter or detect_delimiter(first_line)
        headers = [h.strip() for h in first_line.split(delimiter)]

        mapping = map_columns(headers, config.input.columns)
        quality_notes.extend(mapping.quality_notes)

        if not mapping.has_required:
            quality_notes.append(
                DataQualityNote(
                    level="warning",
                    message="Missing required columns — analysis may be incomplete",
                )
            )

        accumulators: dict[str, LabelAccumulator] = {}
        row_count = 0
        parse_errors = 0

        for line in raw_stream:
            stripped = line.strip()
            if not stripped:
                continue

            values = stripped.split(delimiter)
            raw_dict = {
                headers[i]: values[i] if i < len(values) else ""
                for i in range(len(headers))
            }
            parsed = parse_row(raw_dict, mapping)

            if parsed is None:
                parse_errors += 1
                continue

            row_count += 1
            acc = accumulators.setdefault(parsed.label, LabelAccumulator())
            acc.count += 1
            acc.elapsed_values.append(parsed.elapsed_ms)

            if parsed.timestamp_ms is not None:
                acc.timestamps.append(parsed.timestamp_ms)

            if parsed.success is not None and not parsed.success:
                acc.error_count += 1

            if parsed.bytes_received is not None:
                acc.bytes_values.append(parsed.bytes_received)

        if parse_errors > 0:
            quality_notes.append(
                DataQualityNote(
                    level="warning",
                    message=f"{parse_errors} rows could not be parsed and were skipped",
                )
            )

        logger.info(
            "Read %d rows across %d labels (%d parse errors)",
            row_count,
            len(accumulators),
            parse_errors,
        )

    finally:
        raw_stream.close()

    return accumulators, mapping, quality_notes


def analyze(
    file_path: str | Path,
    config: JTLConfig,
    trace_id: str,
) -> Report:
    """Analyze a JTL file and produce a Report."""
    file_path = Path(file_path)
    logger.info("Analyzing %s", file_path)

    accumulators, mapping, quality_notes = _read_and_accumulate(file_path, config)

    # Pass 2: compute per-label metrics
    label_metrics: dict[str, LabelMetrics] = {}
    all_elapsed: list[float] = []
    all_timestamps: list[float] = []
    total_errors = 0
    total_count = 0

    for label_name, acc in accumulators.items():
        agg = compute_aggregates(
            acc.elapsed_values, acc.error_count, acc.count, config.percentiles
        )
        throughput = (
            compute_throughput(acc.timestamps, acc.count) if config.throughput.enabled else None
        )

        bytes_mean = (
            sum(acc.bytes_values) / len(acc.bytes_values) if acc.bytes_values else None
        )

        lm = LabelMetrics(
            label=label_name,
            count=acc.count,
            error_count=acc.error_count,
            error_rate=agg["error_rate"],
            mean_ms=agg["mean_ms"],
            min_ms=agg["min_ms"],
            max_ms=agg["max_ms"],
            stddev_ms=agg["stddev_ms"],
            percentiles=agg["percentiles"],
            tail_gap_ms=agg["tail_gap_ms"],
            throughput_rps=throughput,
            bytes_mean=bytes_mean,
        )
        label_metrics[label_name] = lm

        all_elapsed.extend(acc.elapsed_values)
        all_timestamps.extend(acc.timestamps)
        total_errors += acc.error_count
        total_count += acc.count

    # Overall metrics
    overall_agg = compute_aggregates(all_elapsed, total_errors, total_count, config.percentiles)
    overall_throughput = (
        compute_throughput(all_timestamps, total_count) if config.throughput.enabled else None
    )
    duration = (
        (max(all_timestamps) - min(all_timestamps)) / 1000.0
        if len(all_timestamps) >= 2
        else None
    )

    overall = OverallMetrics(
        total_count=total_count,
        total_error_count=total_errors,
        error_rate=overall_agg["error_rate"],
        mean_ms=overall_agg["mean_ms"],
        min_ms=overall_agg["min_ms"],
        max_ms=overall_agg["max_ms"],
        stddev_ms=overall_agg["stddev_ms"],
        percentiles=overall_agg["percentiles"],
        tail_gap_ms=overall_agg["tail_gap_ms"],
        throughput_rps=overall_throughput,
        duration_seconds=duration,
    )

    # Rules evaluation
    core_rules = [r.to_core_rule() for r in config.rules]
    rule_hits = evaluate_rules(label_metrics, overall, core_rules, scope="analyze")
    gating_failed = any(h.gate for h in rule_hits)

    logger.info(
        "Analysis complete: %d labels, %d rule hits, gating=%s",
        len(label_metrics),
        len(rule_hits),
        gating_failed,
    )

    return Report(
        trace_id=trace_id,
        file_path=str(file_path),
        overall=overall,
        labels=list(label_metrics.values()),
        rule_hits=rule_hits,
        data_quality_notes=quality_notes,
        gating_failed=gating_failed,
    )


def compare(
    run_path: str | Path,
    baseline_path: str | Path,
    config: JTLConfig,
    trace_id: str,
) -> CompareResult:
    """Compare a run against a baseline."""
    logger.info("Comparing %s vs baseline %s", run_path, baseline_path)

    run_report = analyze(run_path, config, trace_id)
    baseline_report = analyze(baseline_path, config, f"{trace_id}-baseline")

    # Build lookup
    baseline_by_label = {lm.label: lm for lm in baseline_report.labels}
    run_by_label = {lm.label: lm for lm in run_report.labels}
    weights = config.compare.weights
    floor = config.compare.baseline_floor

    label_deltas: list[LabelDelta] = []

    for label_name, run_lm in run_by_label.items():
        base_lm = baseline_by_label.get(label_name)
        if base_lm is None:
            continue

        delta_abs: dict[str, float] = {}
        delta_pct: dict[str, float] = {}

        # Compute deltas for key metrics
        for metric in ["mean_ms", "min_ms", "max_ms", "stddev_ms", "error_rate"]:
            run_val = getattr(run_lm, metric)
            base_val = getattr(base_lm, metric)
            delta_abs[metric] = run_val - base_val
            denom = max(abs(base_val), floor)
            delta_pct[metric] = ((run_val - base_val) / denom) * 100

        # Percentile deltas
        for pct_key in run_lm.percentiles:
            run_val = run_lm.percentiles.get(pct_key, 0.0)
            base_val = base_lm.percentiles.get(pct_key, 0.0)
            delta_abs[f"{pct_key}_ms"] = run_val - base_val
            denom = max(abs(base_val), floor)
            delta_pct[f"{pct_key}_ms"] = ((run_val - base_val) / denom) * 100

        # Throughput delta (inverted: decrease is regression)
        if run_lm.throughput_rps is not None and base_lm.throughput_rps is not None:
            delta_abs["throughput_rps"] = run_lm.throughput_rps - base_lm.throughput_rps
            denom = max(abs(base_lm.throughput_rps), floor)
            delta_pct["throughput_rps"] = (
                (run_lm.throughput_rps - base_lm.throughput_rps) / denom
            ) * 100

        # Degradation score
        score = 0.0
        weight_map = {
            "p95_ms": weights.p95_ms,
            "p99_ms": weights.p99_ms,
            "error_rate": weights.error_rate,
            "throughput_rps": weights.throughput_rps,
        }
        for metric_key, weight in weight_map.items():
            pct_change = delta_pct.get(metric_key, 0.0)
            if metric_key == "throughput_rps":
                score += max(0, -pct_change) * weight  # Decrease is bad
            else:
                score += max(0, pct_change) * weight  # Increase is bad

        label_deltas.append(
            LabelDelta(
                label=label_name,
                run=run_lm,
                baseline=base_lm,
                delta_abs=delta_abs,
                delta_pct=delta_pct,
                degradation_score=score,
            )
        )

    # Sort by degradation score
    label_deltas.sort(key=lambda d: d.degradation_score, reverse=True)
    top_regressions = [d for d in label_deltas if d.degradation_score > 0][:10]
    top_improvements = sorted(
        [d for d in label_deltas if d.degradation_score <= 0],
        key=lambda d: d.degradation_score,
    )[:10]

    # Compare rules
    core_rules = [r.to_core_rule() for r in config.rules]
    compare_label_metrics = {lm.label: lm for lm in run_report.labels}
    compare_hits = evaluate_rules(
        compare_label_metrics, run_report.overall, core_rules, scope="compare"
    )
    all_hits = run_report.rule_hits + compare_hits
    gating_failed = any(h.gate for h in all_hits)

    logger.info(
        "Comparison complete: %d label deltas, %d regressions",
        len(label_deltas),
        len(top_regressions),
    )

    return CompareResult(
        trace_id=trace_id,
        run_file=str(run_path),
        baseline_file=str(baseline_path),
        run_report=run_report,
        baseline_report=baseline_report,
        label_deltas=label_deltas,
        top_regressions=top_regressions,
        top_improvements=top_improvements,
        rule_hits=all_hits,
        gating_failed=gating_failed,
    )
