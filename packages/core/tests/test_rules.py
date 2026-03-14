"""Tests for arcticlens_core.rules."""

import pytest
from arcticlens_core.models import (
    LabelMetrics,
    OverallMetrics,
    RuleCondition,
    RuleConfig,
    Severity,
)
from arcticlens_core.rules import evaluate_rules


@pytest.fixture
def sample_label_metrics():
    return {
        "GET /api/users": LabelMetrics(
            label="GET /api/users",
            count=100,
            error_count=5,
            error_rate=0.05,
            mean_ms=150.0,
            min_ms=50.0,
            max_ms=500.0,
            stddev_ms=80.0,
            percentiles={"p50": 120.0, "p90": 300.0, "p95": 400.0, "p99": 480.0},
            throughput_rps=10.0,
        ),
        "POST /api/orders": LabelMetrics(
            label="POST /api/orders",
            count=50,
            error_count=10,
            error_rate=0.20,
            mean_ms=500.0,
            min_ms=100.0,
            max_ms=5000.0,
            stddev_ms=800.0,
            percentiles={"p50": 300.0, "p90": 1000.0, "p95": 3500.0, "p99": 4800.0},
            throughput_rps=5.0,
        ),
    }


@pytest.fixture
def sample_overall():
    return OverallMetrics(
        total_count=150,
        total_error_count=15,
        error_rate=0.10,
        mean_ms=250.0,
        min_ms=50.0,
        max_ms=5000.0,
        stddev_ms=400.0,
        percentiles={"p50": 200.0, "p90": 600.0, "p95": 2000.0, "p99": 4500.0},
        throughput_rps=15.0,
    )


class TestSimpleRules:
    @pytest.mark.parametrize(
        "metric,op,value,per_label,expected_hits",
        [
            ("error_rate", ">=", 0.10, True, 1),  # Only POST hits
            ("error_rate", ">=", 0.05, True, 2),  # Both hit
            ("error_rate", ">=", 0.50, True, 0),  # Neither
            ("p95_ms", ">=", 3000, True, 1),  # Only POST
            ("error_rate", ">=", 0.10, False, 1),  # Overall hits
        ],
    )
    def test_simple_rule(
        self, sample_label_metrics, sample_overall, metric, op, value, per_label, expected_hits
    ):
        rules = [
            RuleConfig(
                name="test",
                metric=metric,
                op=op,
                value=value,
                severity=Severity.MAJOR,
                per_label=per_label,
            )
        ]
        hits = evaluate_rules(sample_label_metrics, sample_overall, rules)
        assert len(hits) == expected_hits


class TestWhenAll:
    def test_both_conditions_met(self, sample_label_metrics, sample_overall):
        rules = [
            RuleConfig(
                name="slow_and_errors",
                when_all=[
                    RuleCondition(metric="p95_ms", op=">=", value=3000),
                    RuleCondition(metric="error_rate", op=">=", value=0.10),
                ],
                severity=Severity.CRITICAL,
                per_label=True,
            )
        ]
        hits = evaluate_rules(sample_label_metrics, sample_overall, rules)
        assert len(hits) == 1
        assert hits[0].label == "POST /api/orders"

    def test_only_one_condition_met(self, sample_label_metrics, sample_overall):
        rules = [
            RuleConfig(
                name="slow_and_errors",
                when_all=[
                    RuleCondition(metric="p95_ms", op=">=", value=3000),
                    RuleCondition(metric="error_rate", op=">=", value=0.50),
                ],
                severity=Severity.CRITICAL,
                per_label=True,
            )
        ]
        hits = evaluate_rules(sample_label_metrics, sample_overall, rules)
        assert len(hits) == 0


class TestWhenAny:
    def test_any_condition(self, sample_label_metrics, sample_overall):
        rules = [
            RuleConfig(
                name="concern",
                when_any=[
                    RuleCondition(metric="p99_ms", op=">=", value=4500),
                    RuleCondition(metric="error_rate", op=">=", value=0.50),
                ],
                severity=Severity.MAJOR,
                per_label=True,
            )
        ]
        hits = evaluate_rules(sample_label_metrics, sample_overall, rules)
        assert len(hits) == 1  # POST p99 = 4800 >= 4500


class TestGating:
    def test_gate_flag(self, sample_label_metrics, sample_overall):
        rules = [
            RuleConfig(
                name="gate_test",
                metric="error_rate",
                op=">=",
                value=0.10,
                severity=Severity.CRITICAL,
                gate=True,
                per_label=True,
            )
        ]
        hits = evaluate_rules(sample_label_metrics, sample_overall, rules)
        assert any(h.gate for h in hits)


class TestScope:
    def test_compare_scope_skipped_in_analyze(self, sample_label_metrics, sample_overall):
        rules = [
            RuleConfig(
                name="compare_only",
                metric="error_rate",
                op=">=",
                value=0.01,
                severity=Severity.INFO,
                scope="compare",
                per_label=True,
            )
        ]
        hits = evaluate_rules(sample_label_metrics, sample_overall, rules, scope="analyze")
        assert len(hits) == 0
