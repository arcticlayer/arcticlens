"""Pydantic config model for JTL Analyzer YAML configuration."""

from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import BaseModel, Field

from arcticlens_core.models import RuleCondition, Severity

_DEFAULT_CONFIG_PATH = Path(__file__).parent / "default.yml"


class InputConfig(BaseModel):
    columns: list[str] | None = None  # None = auto-detect
    delimiter: str | None = None  # None = auto-detect


class ThroughputConfig(BaseModel):
    enabled: bool = True


class CompareWeights(BaseModel):
    p95_ms: float = 3.0
    error_rate: float = 5.0
    throughput_rps: float = 2.0
    p99_ms: float = 2.0


class CompareConfig(BaseModel):
    weights: CompareWeights = Field(default_factory=CompareWeights)
    baseline_floor: float = 1.0


class RuleConditionYAML(BaseModel):
    metric: str
    op: str
    value: float


class RuleConfigYAML(BaseModel):
    """Rule definition from YAML config."""

    name: str
    metric: str | None = None
    op: str | None = None
    value: float | None = None
    when_all: list[RuleConditionYAML] | None = None
    when_any: list[RuleConditionYAML] | None = None
    severity: Severity = Severity.INFO
    gate: bool = False
    per_label: bool = False
    scope: str = "analyze"

    def to_core_rule(self) -> "RuleConfig":
        """Convert to core RuleConfig model."""
        from arcticlens_core.models import RuleConfig

        return RuleConfig(
            name=self.name,
            metric=self.metric,
            op=self.op,
            value=self.value,
            when_all=(
                [RuleCondition(metric=c.metric, op=c.op, value=c.value) for c in self.when_all]
                if self.when_all
                else None
            ),
            when_any=(
                [RuleCondition(metric=c.metric, op=c.op, value=c.value) for c in self.when_any]
                if self.when_any
                else None
            ),
            severity=self.severity,
            gate=self.gate,
            per_label=self.per_label,
            scope=self.scope,
        )


class AIConfig(BaseModel):
    enabled: bool = True
    provider: str = "anthropic"
    model: str = "claude-sonnet-4-5-20250929"


class JTLConfig(BaseModel):
    """Top-level configuration for JTL Analyzer."""

    input: InputConfig = Field(default_factory=InputConfig)
    percentiles: list[int] = Field(default=[50, 90, 95, 99])
    throughput: ThroughputConfig = Field(default_factory=ThroughputConfig)
    compare: CompareConfig = Field(default_factory=CompareConfig)
    rules: list[RuleConfigYAML] = Field(default_factory=list)
    ai: AIConfig = Field(default_factory=AIConfig)

    @classmethod
    def from_yaml(cls, path: str | Path) -> JTLConfig:
        """Load config from a YAML file."""
        with open(path, encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        return cls.model_validate(data)

    @classmethod
    def default(cls) -> JTLConfig:
        """Load the built-in default configuration."""
        return cls.from_yaml(_DEFAULT_CONFIG_PATH)
