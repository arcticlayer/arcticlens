"""JTL/CSV file reader with column mapping and missing column handling."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path

from arcticlens_core.io import detect_delimiter, detect_format, FileFormat
from arcticlens_core.models import DataQualityNote

logger = logging.getLogger("arcticlens")

# Standard JMeter JTL columns
STANDARD_COLUMNS = [
    "timeStamp", "elapsed", "label", "responseCode", "responseMessage",
    "threadName", "dataType", "success", "failureMessage", "bytes",
    "sentBytes", "grpThreads", "allThreads", "URL", "Latency",
    "IdleTime", "Connect",
]

REQUIRED_COLUMNS = {"elapsed", "label"}
OPTIONAL_COLUMNS = {
    "timeStamp", "success", "responseCode", "responseMessage",
    "threadName", "bytes", "Latency", "Connect", "grpThreads", "allThreads",
}


@dataclass
class ColumnMapping:
    """Maps detected columns to their roles."""

    elapsed: str | None = None
    label: str | None = None
    timestamp: str | None = None
    success: str | None = None
    response_code: str | None = None
    response_message: str | None = None
    thread_name: str | None = None
    bytes_col: str | None = None
    latency: str | None = None
    connect: str | None = None
    grp_threads: str | None = None
    all_threads: str | None = None
    quality_notes: list[DataQualityNote] = field(default_factory=list)

    @property
    def has_required(self) -> bool:
        return self.elapsed is not None and self.label is not None


def map_columns(
    headers: list[str],
    expected_columns: list[str] | None = None,
) -> ColumnMapping:
    """Map CSV/JTL headers to standard column roles.

    If expected_columns is provided, use those as the mapping.
    Otherwise, auto-detect from standard JTL headers (case-insensitive).
    """
    mapping = ColumnMapping()

    if expected_columns:
        header_set = set(expected_columns)
    else:
        header_set = set(headers)

    # Build case-insensitive lookup
    header_lower = {h.lower().strip(): h for h in header_set}

    col_map = {
        "elapsed": "elapsed",
        "label": "label",
        "timestamp": "timestamp",
        "success": "success",
        "responsecode": "response_code",
        "responsemessage": "response_message",
        "threadname": "thread_name",
        "bytes": "bytes_col",
        "latency": "latency",
        "connect": "connect",
        "grpthreads": "grp_threads",
        "allthreads": "all_threads",
    }

    for std_name, attr_name in col_map.items():
        if std_name in header_lower:
            setattr(mapping, attr_name, header_lower[std_name])
        else:
            if std_name in ("elapsed", "label"):
                mapping.quality_notes.append(
                    DataQualityNote(
                        level="warning",
                        message=f"Required column '{std_name}' not found in headers",
                    )
                )
                logger.warning("Required column '%s' not found", std_name)
            else:
                mapping.quality_notes.append(
                    DataQualityNote(
                        level="info",
                        message=f"Optional column '{std_name}' not found — related metrics will be unavailable",
                    )
                )
                logger.debug("Optional column '%s' not found", std_name)

    return mapping


@dataclass
class ParsedRow:
    """A single parsed JTL row with typed values."""

    label: str
    elapsed_ms: float
    timestamp_ms: float | None = None
    success: bool | None = None
    response_code: str | None = None
    response_message: str | None = None
    thread_name: str | None = None
    bytes_received: int | None = None
    latency_ms: float | None = None
    connect_ms: float | None = None


def parse_row(raw: dict[str, str], mapping: ColumnMapping) -> ParsedRow | None:
    """Parse a raw CSV dict row into a typed ParsedRow using column mapping.

    Returns None if required fields are missing or unparseable.
    """
    try:
        label = raw.get(mapping.label or "", "").strip()
        elapsed_str = raw.get(mapping.elapsed or "", "").strip()
        if not label or not elapsed_str:
            return None
        elapsed_ms = float(elapsed_str)
    except (ValueError, TypeError):
        return None

    row = ParsedRow(label=label, elapsed_ms=elapsed_ms)

    if mapping.timestamp and mapping.timestamp in raw:
        try:
            row.timestamp_ms = float(raw[mapping.timestamp].strip())
        except (ValueError, TypeError):
            pass

    if mapping.success and mapping.success in raw:
        val = raw[mapping.success].strip().lower()
        row.success = val in ("true", "1", "yes")

    if mapping.response_code and mapping.response_code in raw:
        row.response_code = raw[mapping.response_code].strip()

    if mapping.response_message and mapping.response_message in raw:
        row.response_message = raw[mapping.response_message].strip()

    if mapping.thread_name and mapping.thread_name in raw:
        row.thread_name = raw[mapping.thread_name].strip()

    if mapping.bytes_col and mapping.bytes_col in raw:
        try:
            row.bytes_received = int(raw[mapping.bytes_col].strip())
        except (ValueError, TypeError):
            pass

    if mapping.latency and mapping.latency in raw:
        try:
            row.latency_ms = float(raw[mapping.latency].strip())
        except (ValueError, TypeError):
            pass

    if mapping.connect and mapping.connect in raw:
        try:
            row.connect_ms = float(raw[mapping.connect].strip())
        except (ValueError, TypeError):
            pass

    return row
