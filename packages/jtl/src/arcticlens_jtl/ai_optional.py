"""Optional AI summarizer using pydantic-ai. Only installed with [ai] extra."""

from __future__ import annotations

import logging
import os

from arcticlens_core.models import AINarrative, CompareResult, Report

logger = logging.getLogger("arcticlens")

SYSTEM_PROMPT = """You are a performance engineering analyst for ArcticLens.
You are given a structured performance report with computed metrics and rule evaluation results.

STRICT RULES:
- You must ONLY reference numbers that appear in the provided metrics.
- Do NOT estimate, interpolate, extrapolate, or fabricate any values.
- Do NOT invent labels, endpoints, or metric names not present in the data.
- When citing a metric, include the exact value from the report.
- Structure your response as: narrative summary, prioritized findings, and recommended next steps.
- If data quality issues are noted, acknowledge them prominently.

Your role is to help the user understand the results and decide what to investigate next.
You are NOT computing anything — all computation is already done."""


def is_ai_available() -> bool:
    """Check if AI dependencies are installed and API key is set."""
    try:
        import pydantic_ai  # noqa: F401
    except ImportError:
        return False
    return bool(os.environ.get("ANTHROPIC_API_KEY"))


async def generate_narrative(
    report: Report,
    model: str = "claude-sonnet-4-5-20250929",
    provider: str = "anthropic",
) -> AINarrative | None:
    """Generate AI narrative from a computed report.

    Returns None if AI is unavailable or fails.
    """
    if not is_ai_available():
        logger.warning(
            "AI narrative skipped: pydantic-ai not installed or ANTHROPIC_API_KEY not set"
        )
        return None

    try:
        from pydantic_ai import Agent

        agent = Agent(
            f"{provider}:{model}",
            system_prompt=SYSTEM_PROMPT,
            output_type=AINarrative,
        )

        # Prepare context: only computed metrics, never raw data
        context = report.model_dump_json(indent=2, exclude={"ai_narrative"})
        prompt = (
            "Analyze this performance report and provide a narrative summary:\n\n" + context
        )

        result = await agent.run(prompt)
        logger.info("AI narrative generated successfully")
        return result.output

    except Exception as e:
        logger.error("AI narrative generation failed: %s", e)
        return None


async def generate_compare_narrative(
    result: CompareResult,
    model: str = "claude-sonnet-4-5-20250929",
    provider: str = "anthropic",
) -> AINarrative | None:
    """Generate AI narrative for a comparison report."""
    if not is_ai_available():
        logger.warning(
            "AI narrative skipped: pydantic-ai not installed or ANTHROPIC_API_KEY not set"
        )
        return None

    try:
        from pydantic_ai import Agent

        agent = Agent(
            f"{provider}:{model}",
            system_prompt=SYSTEM_PROMPT,
            output_type=AINarrative,
        )

        context = result.model_dump_json(indent=2, exclude={"ai_narrative"})
        prompt = (
            "Analyze this performance comparison report and provide a narrative summary "
            "focusing on regressions and improvements:\n\n" + context
        )

        run_result = await agent.run(prompt)
        logger.info("AI comparison narrative generated successfully")
        return run_result.output

    except Exception as e:
        logger.error("AI comparison narrative generation failed: %s", e)
        return None
