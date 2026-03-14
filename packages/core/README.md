# arcticlens-core

Shared library for the [ArcticLens](../../README.md) performance engineering toolkit.

## Purpose

`arcticlens-core` provides the stable foundation that all ArcticLens products build on:

- **Pydantic models** — Shared data structures for metrics, reports, rule hits, and AI narrative
- **Statistics** — Exact percentile computation, aggregation functions, throughput calculation
- **Rules engine** — Evaluate YAML-defined rules against computed metrics with severity levels and CI gating
- **IO utilities** — File format detection, streaming CSV reader, compressed file support (.gz, .tar.gz)
- **Markdown rendering** — Generate clean Markdown reports from Pydantic models
- **Structured logging** — Trace-ID-based logging with console and file handlers

## Installation

```bash
# As a dependency of another ArcticLens product (automatic)
pip install arcticlens-jtl  # pulls in arcticlens-core

# Standalone (for building custom tools on ArcticLens)
pip install arcticlens-core
```

## Public API

### Models (`arcticlens_core.models`)

| Model | Description |
|-------|-------------|
| `MetricRow` | Single parsed row from a performance test result |
| `LabelMetrics` | Aggregated metrics for one label (endpoint/transaction) |
| `OverallMetrics` | Aggregated metrics across all labels |
| `RuleHit` | A rule evaluation result with severity and evidence |
| `Report` | Complete analysis report — metrics + rule hits + data quality notes |
| `CompareResult` | Baseline comparison — deltas, regressions, improvements, degradation score |
| `AINarrative` | AI-generated summary (validated, no fabricated numbers) |
| `AIFinding` | Single AI finding with evidence reference |

### Statistics (`arcticlens_core.stats`)

```python
from arcticlens_core.stats import compute_percentiles, compute_aggregates, compute_throughput

# Exact percentiles from sorted array
percentiles = compute_percentiles(elapsed_values, [50, 90, 95, 99])

# Full aggregation: count, mean, min, max, stddev, percentiles, error_rate
aggregates = compute_aggregates(elapsed_values, error_count, total_count, percentile_list)

# Throughput from timestamps
throughput = compute_throughput(timestamps, duration_seconds)
```

### Rules Engine (`arcticlens_core.rules`)

```python
from arcticlens_core.rules import evaluate_rules

hits = evaluate_rules(
    label_metrics={"GET /api/users": metrics},
    overall_metrics=overall,
    rules_config=config.rules,
)
# Returns list[RuleHit] with severity, gate flag, evidence
```

Supported rule features:
- Operators: `>`, `>=`, `<`, `<=`, `==`, `!=`
- Logical groups: `when_all`, `when_any`
- Scope: `per_label` (evaluated for each label) or global
- Scope: `compare` (only evaluated in compare mode)
- Severity: `info`, `minor`, `major`, `critical`
- Gating: `gate: true` triggers non-zero exit code

### IO (`arcticlens_core.io`)

```python
from arcticlens_core.io import detect_format, stream_csv, open_compressed

# Auto-detect file format
fmt = detect_format("results.jtl.gz")  # Format.GZIP_CSV

# Stream rows from any supported format
for row in stream_csv("results.jtl"):
    process(row)
```

Supported formats: `.csv`, `.jtl`, `.gz` (gzipped CSV), `.tar.gz` (tar archive containing CSV)

### Markdown Rendering (`arcticlens_core.render_md`)

```python
from arcticlens_core.render_md import render_markdown

md_content = render_markdown(report)
# Returns formatted Markdown string
```

### Logging (`arcticlens_core.logging`)

```python
from arcticlens_core.logging import setup_logging

logger = setup_logging(trace_id="abc-123")
logger.info("Processing 15 labels")
# Console: [INFO] Processing 15 labels
# File (./logs/arcticlens-abc-123.log): 2026-02-14T10:30:00 | abc-123 | INFO | module | Processing 15 labels
```

## Dependencies

Minimal by design:
- `pydantic` (v2) — models and validation
- `pyyaml` — YAML config parsing

No numpy, pandas, or scipy.

## For Contributors

See [CONTRIBUTING.md](../../CONTRIBUTING.md) and [docs/architecture.md](../../docs/architecture.md) for how core fits into the monorepo.

## Part of ArcticLens

This package is part of the [ArcticLens](../../README.md) toolkit. See the [product roadmap](../../docs/product-roadmap.md) for upcoming tools:

- **JTL Analyzer** — JMeter result analysis (available now)
- **Production Usage Profiler** — Compare test coverage to production traffic
- **Baseline Vault** — Store and retrieve golden baselines
- **Regression Gate** — CI/CD performance quality gate
- And [more](../../docs/product-roadmap.md)...

## License

Apache-2.0
