"""YAML-driven rules engine for evaluating metrics against thresholds."""

from __future__ import annotations

import operator as op_module
from typing import TYPE_CHECKING

from arcticlens_core.models import RuleHit, Severity

if TYPE_CHECKING:
    from arcticlens_core.models import LabelMetrics, OverallMetrics, RuleConfig

OPERATORS: dict[str, callable] = {
    ">": op_module.gt,
    ">=": op_module.ge,
    "<": op_module.lt,
    "<=": op_module.le,
    "==": op_module.eq,
    "!=": op_module.ne,
}


def _get_metric_value(metrics_dict: dict[str, float], metric_name: str) -> float | None:
    """Extract a metric value from a flattened metrics dict."""
    return metrics_dict.get(metric_name)


def _flatten_label_metrics(m: LabelMetrics) -> dict[str, float]:
    """Flatten LabelMetrics into a simple metric_name -> value dict."""
    flat: dict[str, float] = {
        "count": float(m.count),
        "error_count": float(m.error_count),
        "error_rate": m.error_rate,
        "mean_ms": m.mean_ms,
        "min_ms": m.min_ms,
        "max_ms": m.max_ms,
        "stddev_ms": m.stddev_ms,
        "tail_gap_ms": m.tail_gap_ms,
    }
    for k, v in m.percentiles.items():
        flat[f"{k}_ms"] = v
    if m.throughput_rps is not None:
        flat["throughput_rps"] = m.throughput_rps
    if m.bytes_mean is not None:
        flat["bytes_mean"] = m.bytes_mean
    return flat


def _flatten_overall_metrics(m: OverallMetrics) -> dict[str, float]:
    """Flatten OverallMetrics into a simple metric_name -> value dict."""
    flat: dict[str, float] = {
        "total_count": float(m.total_count),
        "total_error_count": float(m.total_error_count),
        "error_rate": m.error_rate,
        "mean_ms": m.mean_ms,
        "min_ms": m.min_ms,
        "max_ms": m.max_ms,
        "stddev_ms": m.stddev_ms,
        "tail_gap_ms": m.tail_gap_ms,
    }
    for k, v in m.percentiles.items():
        flat[f"{k}_ms"] = v
    if m.throughput_rps is not None:
        flat["throughput_rps"] = m.throughput_rps
    return flat


def _evaluate_condition(
    metrics_dict: dict[str, float],
    metric: str,
    op_str: str,
    value: float,
) -> tuple[bool, float | None]:
    """Evaluate a single condition. Returns (matched, actual_value)."""
    actual = _get_metric_value(metrics_dict, metric)
    if actual is None:
        return False, None
    op_func = OPERATORS.get(op_str)
    if op_func is None:
        return False, actual
    return op_func(actual, value), actual


def _evaluate_single_rule(
    rule: RuleConfig,
    metrics_dict: dict[str, float],
    label: str | None,
    scope: str,
) -> RuleHit | None:
    """Evaluate one rule against one set of metrics."""
    if rule.scope != scope:
        return None

    # Simple condition
    if rule.metric and rule.op and rule.value is not None:
        matched, actual = _evaluate_condition(metrics_dict, rule.metric, rule.op, rule.value)
        if matched and actual is not None:
            return RuleHit(
                rule_name=rule.name,
                metric=rule.metric,
                label=label,
                actual_value=actual,
                threshold=rule.value,
                operator=rule.op,
                severity=rule.severity,
                gate=rule.gate,
                message=f"{rule.metric} = {actual:.4f} {rule.op} {rule.value}",
            )
        return None

    # when_all: ALL conditions must match
    if rule.when_all:
        all_matched = True
        evidence_parts: list[str] = []
        first_actual = 0.0
        for cond in rule.when_all:
            matched, actual = _evaluate_condition(metrics_dict, cond.metric, cond.op, cond.value)
            if not matched:
                all_matched = False
                break
            if actual is not None:
                evidence_parts.append(f"{cond.metric}={actual:.4f}")
                first_actual = actual
        if all_matched:
            return RuleHit(
                rule_name=rule.name,
                metric=rule.when_all[0].metric,
                label=label,
                actual_value=first_actual,
                threshold=rule.when_all[0].value,
                operator="when_all",
                severity=rule.severity,
                gate=rule.gate,
                message=f"All conditions met: {', '.join(evidence_parts)}",
            )
        return None

    # when_any: ANY condition triggers
    if rule.when_any:
        for cond in rule.when_any:
            matched, actual = _evaluate_condition(metrics_dict, cond.metric, cond.op, cond.value)
            if matched and actual is not None:
                return RuleHit(
                    rule_name=rule.name,
                    metric=cond.metric,
                    label=label,
                    actual_value=actual,
                    threshold=cond.value,
                    operator=cond.op,
                    severity=rule.severity,
                    gate=rule.gate,
                    message=f"{cond.metric} = {actual:.4f} {cond.op} {cond.value} (when_any)",
                )
        return None

    return None


def evaluate_rules(
    label_metrics: dict[str, LabelMetrics],
    overall_metrics: OverallMetrics,
    rules: list[RuleConfig],
    scope: str = "analyze",
) -> list[RuleHit]:
    """Evaluate all rules against metrics. Returns list of RuleHit for triggered rules."""
    hits: list[RuleHit] = []
    overall_flat = _flatten_overall_metrics(overall_metrics)

    for rule in rules:
        if rule.per_label:
            for label_name, lm in label_metrics.items():
                flat = _flatten_label_metrics(lm)
                hit = _evaluate_single_rule(rule, flat, label_name, scope)
                if hit:
                    hits.append(hit)
        else:
            hit = _evaluate_single_rule(rule, overall_flat, None, scope)
            if hit:
                hits.append(hit)

    return hits
