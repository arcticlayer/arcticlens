# ArcticLens

**Agentic AI for Performance Engineering**

ArcticLens is an open-source toolkit that brings deterministic performance analysis and optional AI-powered insights to your engineering workflow. Each tool in the ArcticLens suite is independently installable, CI-friendly, and designed to work without AI when you need pure computation.

## Design Principles

1. **Deterministic core** — Every metric, comparison, and rule evaluation is computed exactly. No approximations, no AI-generated numbers.
2. **Optional agentic AI** — AI summarizes computed results and suggests next steps. It never invents data. Disable with `--no-ai` and still get complete outputs.
3. **Independent packages** — Install only what you need. Each product is a standalone package.
4. **CI-native** — JSON output, exit codes based on rule gating, and Docker images for every product.
5. **Configuration over code** — YAML-driven thresholds, rules, and weights. No recompilation to change what "bad" means.

## Products

### Available Now

| Product | Package | Description |
|---------|---------|-------------|
| **[JTL Analyzer](packages/jtl/)** | `arcticlens-jtl` | Analyze JMeter .jtl/.csv files — percentiles, error rates, throughput, baseline comparison, YAML rules engine, JSON/Markdown reports |

### Roadmap

| Priority | Product | Description |
|----------|---------|-------------|
| 2 | **Production Usage Profiler** | Ingest production logs/APM data, find top endpoints by frequency and latency, compare against test coverage |
| 3 | **Baseline Vault** | Store/retrieve golden baselines by env/service/version; auto-select baseline for comparisons |
| 4 | **Regression Gate** | GitHub Action — run analyzer in CI, comment on PR with regressions, fail build on threshold breach |
| 5 | **Label Normalizer** | Regex/template rules to normalize JMeter labels (strip IDs, group endpoints) for clean comparisons |
| 6 | **Coverage Diff** | Compare tested endpoints vs production endpoints — find gaps and prioritize test backlog |
| 7 | **Trend Comparator** | Multi-run drift detection, volatility analysis, slow degradation alerts |
| 8 | **Failure Clusterer** | Cluster errors by response code/message patterns, detect new failure modes vs baseline |
| 9 | **Run Quality Linter** | Flag bad runs — too few samples, missing warmup, timestamp gaps, inconsistent columns |

## Quick Start — JTL Analyzer

### Prerequisites

- Python 3.14+
- [uv](https://docs.astral.sh/uv/) package manager

### Install (from source)

```bash
git clone https://github.com/your-org/arcticlens.git
cd arcticlens

# Core + JTL analyzer
uv sync

# With AI support (adds pydantic-ai + anthropic)
uv sync --extra ai
```

### Set up AI (optional)

```bash
export ANTHROPIC_API_KEY=your-key-here
```

No `.env` file — set the environment variable directly or in your shell profile. If no key is set, the analyzer gracefully skips the AI section with a warning.

### Analyze a JMeter result

```bash
# Full analysis with AI narrative (requires API key)
uv run arcticlens-jtl analyze run.jtl -c config.yml --out-md report.md --out-json report.json

# Without AI
uv run arcticlens-jtl analyze run.jtl --no-ai --out-md report.md --out-json report.json

# Compare against baseline
uv run arcticlens-jtl compare run.jtl baseline.jtl -c config.yml --out-md compare.md

# Validate your config file
uv run arcticlens-jtl validate-config config.yml
```

### Docker

```bash
docker build -t arcticlens-jtl packages/jtl/
docker run -v $(pwd)/data:/data arcticlens-jtl analyze /data/run.jtl --out-md /data/report.md
```

## Architecture

```
arcticlens/
├── packages/
│   ├── core/          # arcticlens-core — shared models, stats, rules, IO, rendering
│   └── jtl/           # arcticlens-jtl — JTL/CSV analyzer (first product)
└── README.md
```

- **Core** provides stable interfaces: Pydantic models, statistics functions, rule engine, Markdown renderer, structured logging.
- **Products** own domain-specific logic: file parsing, CLI, config, orchestration.
- **AI** is always a leaf node — it receives computed data and produces validated narrative. Never touches raw input.

## Development

```bash
# Clone and set up
git clone https://github.com/your-org/arcticlens.git
cd arcticlens

# Install all packages in dev mode (requires uv)
uv sync

# Run JTL analyzer tests
uv run pytest packages/jtl/tests/

# Run all tests
uv run pytest

# Lint and format
uv run ruff check .
uv run ruff format .
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

## License

Apache-2.0 — see [LICENSE](LICENSE).
