# Contributing to ArcticLens

Thank you for your interest in contributing to ArcticLens. This guide covers how to get started, what we expect from contributions, and how the project is organized.

## Getting Started

### Prerequisites

- Python 3.14+
- [uv](https://docs.astral.sh/uv/) (Python package manager)
- Docker (optional, for container builds)

### Setup

```bash
git clone https://github.com/your-org/arcticlens.git
cd arcticlens
uv sync
```

This installs all packages in the workspace in development mode with all dependencies.

### Running Tests

```bash
# All tests
uv run pytest

# Specific package
uv run pytest packages/jtl/tests/
uv run pytest packages/core/tests/

# With coverage
uv run pytest --cov=arcticlens_core --cov=arcticlens_jtl
```

### Linting and Formatting

```bash
uv run ruff check .
uv run ruff format .
uv run pyrefly check packages/
```

## Project Structure

ArcticLens is a monorepo with independently installable packages:

- `packages/core/` — Shared library (`arcticlens-core`): models, stats, rules, IO, rendering, logging
- `packages/jtl/` — JTL Analyzer (`arcticlens-jtl`): JMeter result analysis

See [docs/architecture.md](docs/architecture.md) for the full architecture guide.

## Contribution Guidelines

### Code

- **Typing everywhere** — All functions have type annotations.
- **Pydantic models** — Use Pydantic v2 for any data structure that crosses a boundary (config, reports, API).
- **No AI-generated numbers** — If you touch the AI layer, the AI must only reference metrics computed by the deterministic pipeline. See [docs/agentic-ai-guidelines.md](docs/agentic-ai-guidelines.md).
- **Tests required** — Every PR must include tests. Use `pytest.mark.parametrize` for variant testing.
- **No heavy deps** — No numpy, pandas, or scipy. Computation uses stdlib. Discuss in an issue before adding any new dependency.

### Commits

- Use conventional commit messages: `feat:`, `fix:`, `docs:`, `refactor:`, `test:`, `chore:`
- Keep commits focused — one logical change per commit.

### Pull Requests

- Reference the issue number if applicable.
- Include a brief description of what changed and why.
- Ensure all tests pass and linting is clean.
- For new products: open an issue first to discuss the design.

### Adding a New Product

1. Create `packages/<name>/` following the existing structure (see `packages/jtl/` as template).
2. Add a `pyproject.toml` with the package name `arcticlens-<name>`.
3. Depend on `arcticlens-core` for shared functionality.
4. Add a `Dockerfile` following the pattern in `packages/jtl/Dockerfile`.
5. Add the package to the root `pyproject.toml` workspace members.
6. Update the root `README.md` products table.
7. Add documentation to `docs/` and a package-level `README.md`.

## Code of Conduct

Be respectful, constructive, and collaborative. We're building tools to help performance engineers — keep that mission in focus.

## License

By contributing, you agree that your contributions will be licensed under the Apache-2.0 License.
