"""Typer CLI for ArcticLens JTL Analyzer."""

from __future__ import annotations

import asyncio
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated, Optional

import typer
from rich.console import Console

from arcticlens_core.logging import setup_logging
from arcticlens_core.render_md import render_compare_markdown, render_markdown

from arcticlens_jtl.analyzer import analyze as run_analyze, compare as run_compare
from arcticlens_jtl.config.schema import JTLConfig

app = typer.Typer(
    name="arcticlens-jtl",
    help="ArcticLens JTL Analyzer — JMeter .jtl/.csv analysis with optional AI.",
    no_args_is_help=True,
)
console = Console()


@app.command()
def analyze(
    file: Annotated[Path, typer.Argument(help="Path to JTL/CSV file (.jtl, .csv, .gz, .tar.gz)")],
    config: Annotated[
        Optional[Path], typer.Option("-c", "--config", help="YAML config file")
    ] = None,
    out_md: Annotated[
        Optional[Path], typer.Option("--out-md", help="Output Markdown report path")
    ] = None,
    out_json: Annotated[
        Optional[Path], typer.Option("--out-json", help="Output JSON report path")
    ] = None,
    no_ai: Annotated[bool, typer.Option("--no-ai", help="Disable AI narrative")] = False,
) -> None:
    """Analyze a JMeter JTL/CSV result file."""
    ts = datetime.now(timezone.utc).strftime("%d%m%y%H%M%S")
    trace_id = f"{ts}-{uuid.uuid4().hex[:8]}"
    logger = setup_logging(trace_id=trace_id)

    try:
        # Load config
        if config:
            logger.info("Loading config from %s", config)
            cfg = JTLConfig.from_yaml(config)
        else:
            logger.info("Using default config")
            cfg = JTLConfig.default()

        if no_ai:
            cfg.ai.enabled = False

        # Validate input file
        if not file.exists():
            console.print(f"[red]Error:[/red] File not found: {file}")
            raise typer.Exit(code=1)

        # Run analysis
        report = run_analyze(file, cfg, trace_id)

        # Optional AI narrative
        if cfg.ai.enabled:
            from arcticlens_jtl.ai_optional import generate_narrative

            narrative = asyncio.run(generate_narrative(report, cfg.ai.model, cfg.ai.provider))
            if narrative:
                report.ai_narrative = narrative
        elif no_ai:
            logger.warning("AI narrative disabled via --no-ai flag")

        # Output
        if out_md:
            md_content = render_markdown(report)
            out_md.write_text(md_content, encoding="utf-8")
            console.print(f"Markdown report written to: {out_md}")

        if out_json:
            json_content = report.model_dump_json(indent=2)
            out_json.write_text(json_content, encoding="utf-8")
            console.print(f"JSON report written to: {out_json}")

        if not out_md and not out_json:
            # Print summary to console
            console.print(render_markdown(report))

        # Exit code based on gating
        if report.gating_failed:
            console.print("[red]FAILED:[/red] One or more gating rules triggered.")
            raise typer.Exit(code=1)

        console.print(f"[green]Analysis complete.[/green] Trace ID: {trace_id}")

    except typer.Exit:
        raise
    except Exception as e:
        logger.exception("Analysis failed")
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(code=1)


@app.command()
def compare(
    run_file: Annotated[Path, typer.Argument(help="Path to current run JTL file")],
    baseline_file: Annotated[Path, typer.Argument(help="Path to baseline JTL file")],
    config: Annotated[
        Optional[Path], typer.Option("-c", "--config", help="YAML config file")
    ] = None,
    out_md: Annotated[
        Optional[Path], typer.Option("--out-md", help="Output Markdown report path")
    ] = None,
    out_json: Annotated[
        Optional[Path], typer.Option("--out-json", help="Output JSON report path")
    ] = None,
    no_ai: Annotated[bool, typer.Option("--no-ai", help="Disable AI narrative")] = False,
) -> None:
    """Compare a JTL run against a baseline."""
    ts = datetime.now(timezone.utc).strftime("%d%m%y%H%M%S")
    trace_id = f"{ts}-{uuid.uuid4().hex[:8]}"
    logger = setup_logging(trace_id=trace_id)

    try:
        cfg = JTLConfig.from_yaml(config) if config else JTLConfig.default()
        if no_ai:
            cfg.ai.enabled = False

        for f, name in [(run_file, "run"), (baseline_file, "baseline")]:
            if not f.exists():
                console.print(f"[red]Error:[/red] {name} file not found: {f}")
                raise typer.Exit(code=1)

        result = run_compare(run_file, baseline_file, cfg, trace_id)

        # Optional AI
        if cfg.ai.enabled:
            from arcticlens_jtl.ai_optional import generate_compare_narrative

            narrative = asyncio.run(
                generate_compare_narrative(result, cfg.ai.model, cfg.ai.provider)
            )
            if narrative:
                result.ai_narrative = narrative

        weight_keys = list(cfg.compare.weights.model_fields.keys())

        if out_md:
            md_content = render_compare_markdown(result, weight_keys=weight_keys)
            out_md.write_text(md_content, encoding="utf-8")
            console.print(f"Comparison report written to: {out_md}")

        if out_json:
            json_content = result.model_dump_json(indent=2)
            out_json.write_text(json_content, encoding="utf-8")
            console.print(f"JSON comparison written to: {out_json}")

        if not out_md and not out_json:
            console.print(render_compare_markdown(result, weight_keys=weight_keys))

        if result.gating_failed:
            console.print("[red]FAILED:[/red] Gating rules triggered.")
            raise typer.Exit(code=1)

        console.print(f"[green]Comparison complete.[/green] Trace ID: {trace_id}")

    except typer.Exit:
        raise
    except Exception as e:
        logger.exception("Comparison failed")
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(code=1)


@app.command()
def validate_config(
    config_file: Annotated[Path, typer.Argument(help="Path to YAML config to validate")],
) -> None:
    """Validate a YAML configuration file."""
    try:
        cfg = JTLConfig.from_yaml(config_file)
        console.print(f"[green]Config valid![/green] {len(cfg.rules)} rules defined.")
        console.print(f"  Percentiles: {cfg.percentiles}")
        console.print(f"  AI enabled: {cfg.ai.enabled}")
        console.print(f"  Throughput: {cfg.throughput.enabled}")
    except FileNotFoundError:
        console.print(f"[red]Error:[/red] Config file not found: {config_file}")
        raise typer.Exit(code=1)
    except Exception as e:
        console.print(f"[red]Invalid config:[/red] {e}")
        raise typer.Exit(code=1)
