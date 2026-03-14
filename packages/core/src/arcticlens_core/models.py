"""Pydantic models for ArcticLens structured output."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class Severity(str, Enum):
    INFO = "info"
    MINOR = "minor"
    MAJOR = "major"
    CRITICAL = "critical"


class LabelMetrics(BaseModel):
    """Aggregated metrics for a single label (endpoint/transaction)."""

    label: str
    count: int
    error_count: int = 0
    error_rate: float = 0.0
    mean_ms: float
    min_ms: float
    max_ms: float
    stddev_ms: float = 0.0
    percentiles: dict[str, float] = Field(
        default_factory=dict,
        description="Percentile values, e.g. {'p50': 120.0, 'p90': 350.0}",
    )
    tail_gap_ms: float = Field(0.0, description="p95 - p50 spread")
    throughput_rps: float | None = None
    bytes_mean: float | None = None


class OverallMetrics(BaseModel):
    """Aggregated metrics across all labels."""

    total_count: int
    total_error_count: int = 0
    error_rate: float = 0.0
    mean_ms: float
    min_ms: float
    max_ms: float
    stddev_ms: float = 0.0
    percentiles: dict[str, float] = Field(default_factory=dict)
    tail_gap_ms: float = 0.0
    throughput_rps: float | None = None
    duration_seconds: float | None = None


class DataQualityNote(BaseModel):
    """A note about data quality or missing columns."""

    level: str = "warning"  # info, warning
    message: str


class RuleHit(BaseModel):
    """Result of a rule evaluation."""

    rule_name: str
    metric: str
    label: str | None = None  # None for overall rules
    actual_value: float
    threshold: float
    operator: str
    severity: Severity
    gate: bool = False
    message: str = ""


class RuleCondition(BaseModel):
    """Single condition within a rule."""

    metric: str
    op: str
    value: float


class RuleConfig(BaseModel):
    """Configuration for a single rule."""

    name: str
    metric: str | None = None
    op: str | None = None
    value: float | None = None
    when_all: list[RuleCondition] | None = None
    when_any: list[RuleCondition] | None = None
    severity: Severity = Severity.INFO
    gate: bool = False
    per_label: bool = False
    scope: str = "analyze"  # "analyze" or "compare"


class AIFinding(BaseModel):
    """Single AI finding with evidence reference."""

    label: str
    finding: str
    severity: str
    evidence: str


class AINarrative(BaseModel):
    """AI-generated summary — validated, never fabricated."""

    narrative: str
    prioritized_findings: list[AIFinding] = Field(default_factory=list)
    next_steps: list[str] = Field(default_factory=list)
    data_quality_notes: list[str] = Field(default_factory=list)


class Report(BaseModel):
    """Complete analysis report."""

    version: str = "0.1.0"
    trace_id: str
    file_path: str
    overall: OverallMetrics
    labels: list[LabelMetrics]
    rule_hits: list[RuleHit] = Field(default_factory=list)
    data_quality_notes: list[DataQualityNote] = Field(default_factory=list)
    ai_narrative: AINarrative | None = None
    gating_failed: bool = False


class LabelDelta(BaseModel):
    """Delta between run and baseline for one label."""

    label: str
    run: LabelMetrics
    baseline: LabelMetrics
    delta_abs: dict[str, float] = Field(default_factory=dict)
    delta_pct: dict[str, float] = Field(default_factory=dict)
    degradation_score: float = 0.0


class CompareResult(BaseModel):
    """Baseline comparison report."""

    version: str = "0.1.0"
    trace_id: str
    run_file: str
    baseline_file: str
    run_report: Report
    baseline_report: Report
    label_deltas: list[LabelDelta] = Field(default_factory=list)
    top_regressions: list[LabelDelta] = Field(default_factory=list)
    top_improvements: list[LabelDelta] = Field(default_factory=list)
    rule_hits: list[RuleHit] = Field(default_factory=list)
    ai_narrative: AINarrative | None = None
    gating_failed: bool = False
