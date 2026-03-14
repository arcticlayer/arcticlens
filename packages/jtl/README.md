# arcticlens-jtl

**JTL Analyzer** — Deterministic JMeter .jtl/.csv analysis with optional AI narrative.

Part of the [ArcticLens](../../README.md) performance engineering toolkit.

## What It Does

- Analyzes JMeter .jtl/.csv result files (up to 5GB)
- Computes exact percentiles (p50, p90, p95, p99), error rates, throughput, and more
- Compares runs against a baseline with configurable degradation scoring
- Evaluates YAML-defined rules with severity levels and CI gating
- Outputs JSON (structured) and Markdown (human-readable) reports
- Optional AI narrative that summarizes findings and suggests next steps

## Install (from source)

```bash
# From the repo root
uv sync

# With AI support (adds pydantic-ai + anthropic)
uv sync --extra ai
```

## Quick Start

### Analyze a JTL File

```bash
uv run arcticlens-jtl analyze results.jtl --out-md report.md --out-json report.json
```

### Analyze with Custom Config

```bash
uv run arcticlens-jtl analyze results.jtl -c my-config.yml --out-md report.md --out-json report.json
```

### Compare Against Baseline

```bash
uv run arcticlens-jtl compare results.jtl baseline.jtl -c config.yml --out-md compare.md --out-json compare.json
```

### Disable AI

```bash
uv run arcticlens-jtl analyze results.jtl --no-ai --out-md report.md
```

### Validate Configuration

```bash
uv run arcticlens-jtl validate-config my-config.yml
```

## CLI Reference

### `arcticlens-jtl analyze`

Analyze a single JTL/CSV file.

| Flag | Description | Default |
|------|-------------|---------|
| `<file>` | Path to .jtl, .csv, .gz, or .tar.gz file | (required) |
| `-c`, `--config` | Path to YAML config file | Built-in defaults |
| `--out-md` | Output Markdown report path | None |
| `--out-json` | Output JSON report path | None |
| `--no-ai` | Disable AI narrative | AI enabled |

Exit codes:
- `0` — Analysis complete, no gating rules triggered
- `1` — One or more gating rules triggered (CI fail)

### `arcticlens-jtl compare`

Compare a run against a baseline.

| Flag | Description | Default |
|------|-------------|---------|
| `<run_file>` | Path to current run JTL file | (required) |
| `<baseline_file>` | Path to baseline JTL file | (required) |
| `-c`, `--config` | Path to YAML config file | Built-in defaults |
| `--out-md` | Output Markdown comparison report | None |
| `--out-json` | Output JSON comparison report | None |
| `--no-ai` | Disable AI narrative | AI enabled |

### `arcticlens-jtl validate-config`

Validate a YAML configuration file against the schema.

| Flag | Description |
|------|-------------|
| `<config_file>` | Path to YAML config to validate |

## Metrics Computed

### Per Label (Endpoint/Transaction)

| Metric | Description |
|--------|-------------|
| `count` | Total number of samples |
| `error_count` | Number of failed requests |
| `error_rate` | Ratio of errors to total (0.0–1.0) |
| `mean_ms` | Mean response time in milliseconds |
| `min_ms` | Minimum response time |
| `max_ms` | Maximum response time |
| `stddev_ms` | Standard deviation of response times |
| `p50_ms`, `p90_ms`, `p95_ms`, `p99_ms` | Percentiles (configurable list) |
| `tail_gap_ms` | p95 - p50 (tail latency spread) |
| `throughput_rps` | Requests per second (if timestamps available) |
| `bytes_mean` | Mean response size (if `bytes` column present) |

### Overall

Same metrics aggregated across all labels.

### Compare Mode Additional Metrics

| Metric | Description |
|--------|-------------|
| `delta_abs` | Absolute difference from baseline |
| `delta_pct` | Percentage change from baseline (with floor to avoid division blowup) |
| `degradation_score` | Weighted composite score (configurable weights) |

## Configuration

The analyzer ships with sensible defaults. Override with a YAML config file.

### Example Config

```yaml
input:
  columns: null    # null = auto-detect; or list to override
  delimiter: null  # null = auto-detect; or "," or "\t"

percentiles: [50, 90, 95, 99]

throughput:
  enabled: true

compare:
  weights:
    p95_ms: 3
    error_rate: 5
    throughput_rps: 2
    p99_ms: 2
  baseline_floor: 1.0

rules:
  - name: high_error_rate
    metric: error_rate
    op: ">="
    value: 0.05
    severity: critical
    gate: true
    per_label: true

  - name: slow_p95
    metric: p95_ms
    op: ">="
    value: 3000
    severity: major
    gate: false
    per_label: true

  - name: overall_throughput_drop
    metric: throughput_rps_delta_pct
    op: "<="
    value: -20
    severity: critical
    gate: true
    scope: compare

ai:
  enabled: true
  provider: anthropic
  model: claude-sonnet-4-5-20250929
```

### Column Auto-Detection

The analyzer auto-maps these common JTL column headers:

| Column | Purpose | Required |
|--------|---------|----------|
| `timeStamp` | Throughput calculation | Optional (degrades throughput) |
| `elapsed` | Response time metrics | Required |
| `label` | Per-label grouping | Required |
| `success` | Error rate calculation | Optional (degrades error metrics) |
| `responseCode` | Error analysis | Optional |
| `responseMessage` | Error details | Optional |
| `threadName` | Thread analysis | Optional |
| `bytes` | Response size metrics | Optional |
| `Latency` | Server latency | Optional |
| `Connect` | Connection time | Optional |
| `grpThreads` | Thread group concurrency | Optional |
| `allThreads` | Total concurrency | Optional |

Override with `input.columns` in your config if your file uses different headers.

### Delimiter Auto-Detection

The analyzer tries comma first, then tab, then semicolon. Override with `input.delimiter` if needed.

## Supported File Formats

| Format | Extension | Notes |
|--------|-----------|-------|
| CSV/JTL | `.csv`, `.jtl` | Standard delimited text |
| Gzipped | `.gz`, `.gzip` | Gzip-compressed CSV/JTL |
| Tar archive | `.tar.gz`, `.tgz` | Tar containing one CSV/JTL file |

## Rules Engine

Rules are evaluated against computed metrics. Each rule specifies:

- `name` — Human-readable identifier
- `metric` — Which metric to evaluate (e.g., `error_rate`, `p95_ms`)
- `op` — Comparison operator (`>`, `>=`, `<`, `<=`, `==`, `!=`)
- `value` — Threshold
- `severity` — `info`, `minor`, `major`, `critical`
- `gate` — If `true`, triggers non-zero exit code (fails CI)
- `per_label` — If `true`, evaluated for each label independently
- `scope` — `analyze` (default) or `compare` (only in compare mode)

### Advanced Rules

```yaml
rules:
  # when_all: ALL conditions must be true
  - name: slow_and_frequent
    when_all:
      - metric: p95_ms
        op: ">="
        value: 2000
      - metric: count
        op: ">="
        value: 100
    severity: major
    gate: true
    per_label: true

  # when_any: ANY condition triggers the rule
  - name: performance_concern
    when_any:
      - metric: p99_ms
        op: ">="
        value: 5000
      - metric: error_rate
        op: ">="
        value: 0.10
    severity: critical
    gate: true
    per_label: true
```

## AI Narrative

When AI is enabled (default), the analyzer sends computed metrics and rule hits to an AI model that produces:

- **Narrative summary** — Plain-English overview of the results
- **Prioritized findings** — Ordered by severity with evidence references
- **Next steps** — Actionable recommendations

The AI **never invents numbers**. Every metric cited is traceable to the computed report.

### Setup

```bash
export ANTHROPIC_API_KEY=your-key-here
```

No `.env` file — set the environment variable directly or in your shell profile. If no API key is set, the analyzer gracefully skips the AI section with a warning.

## Docker

### Build

```bash
docker build -t arcticlens-jtl -f packages/jtl/Dockerfile .
```

### Run

```bash
# Basic analysis
docker run -v $(pwd)/data:/data arcticlens-jtl \
  analyze /data/results.jtl --out-md /data/report.md --out-json /data/report.json

# With AI
docker run -e ANTHROPIC_API_KEY=$ANTHROPIC_API_KEY \
  -v $(pwd)/data:/data arcticlens-jtl \
  analyze /data/results.jtl --out-md /data/report.md

# Compare mode
docker run -v $(pwd)/data:/data arcticlens-jtl \
  compare /data/run.jtl /data/baseline.jtl --out-md /data/compare.md
```

## Report Examples

See `examples/` for:
- `current.jtl` — Sample JTL file
- `baseline.jtl` — Sample baseline JTL file
- `config.default.yml` — Default configuration
- `report.sample.md` — Example Markdown report
- `report.sample.json` — Example JSON report

## License

Apache-2.0
