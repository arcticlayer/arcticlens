"""Structured logging with trace ID for ArcticLens."""

from __future__ import annotations

import logging
import uuid
from pathlib import Path

LOGS_DIR = Path("./logs")


def setup_logging(
    trace_id: str | None = None,
    console_level: int = logging.INFO,
    file_level: int = logging.DEBUG,
) -> logging.Logger:
    """Set up ArcticLens logging with trace ID, console + file handlers.

    Console: INFO level, clean format for user.
    File: DEBUG level, full trace to ./logs/arcticlens-{trace_id}.log
    """
    if trace_id is None:
        trace_id = uuid.uuid4().hex[:12]

    LOGS_DIR.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger("arcticlens")
    logger.setLevel(logging.DEBUG)

    # Clear any existing handlers (avoid duplicate logs on re-init)
    logger.handlers.clear()

    # Console handler
    console = logging.StreamHandler()
    console.setLevel(console_level)
    console_fmt = logging.Formatter("[%(levelname)s] %(message)s")
    console.setFormatter(console_fmt)
    logger.addHandler(console)

    # File handler
    log_file = LOGS_DIR / f"arcticlens-{trace_id}.log"
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(file_level)
    file_fmt = logging.Formatter(
        f"%(asctime)s | {trace_id} | %(levelname)s | %(name)s.%(module)s | %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )
    file_handler.setFormatter(file_fmt)
    logger.addHandler(file_handler)

    logger.debug("Logging initialized | trace_id=%s | log_file=%s", trace_id, log_file)
    return logger
