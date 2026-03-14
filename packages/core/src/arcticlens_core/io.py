"""File format detection, streaming CSV reader, compressed file support."""

from __future__ import annotations

import csv
import gzip
import io
import tarfile
from enum import Enum
from pathlib import Path
from typing import Iterator


class FileFormat(str, Enum):
    CSV = "csv"
    GZIP_CSV = "gzip_csv"
    TAR_GZ = "tar_gz"


def detect_format(file_path: str | Path) -> FileFormat:
    """Detect file format from extension."""
    path = Path(file_path)
    suffixes = [s.lower() for s in path.suffixes]

    if suffixes[-2:] == [".tar", ".gz"] or path.name.endswith(".tgz"):
        return FileFormat.TAR_GZ
    if suffixes[-1:] in ([".gz"], [".gzip"]):
        return FileFormat.GZIP_CSV
    return FileFormat.CSV


def detect_delimiter(sample_line: str) -> str:
    """Auto-detect CSV delimiter from a sample line."""
    for delim in [",", "\t", ";"]:
        if delim in sample_line:
            return delim
    return ","


def open_file(file_path: str | Path) -> io.TextIOBase:
    """Open a file based on its detected format, returning a text stream."""
    fmt = detect_format(file_path)
    path = Path(file_path)

    if fmt == FileFormat.GZIP_CSV:
        return io.TextIOWrapper(gzip.open(path, "rb"), encoding="utf-8")

    if fmt == FileFormat.TAR_GZ:
        tar = tarfile.open(path, "r:gz")
        for member in tar:
            if member.isfile() and member.name.endswith((".csv", ".jtl")):
                f = tar.extractfile(member)
                if f is not None:
                    return io.TextIOWrapper(f, encoding="utf-8")
        tar.close()
        raise ValueError(f"No .csv or .jtl file found in tar archive: {path}")

    return open(path, encoding="utf-8")


def stream_csv(
    file_path: str | Path,
    delimiter: str | None = None,
    expected_columns: list[str] | None = None,
) -> Iterator[dict[str, str]]:
    """Stream CSV/JTL rows as dicts. Auto-detects delimiter if not specified.

    Yields one dict per row with column headers as keys.
    """
    text_stream = open_file(file_path)

    try:
        first_line = text_stream.readline()
        if not first_line.strip():
            return

        if delimiter is None:
            delimiter = detect_delimiter(first_line)

        headers = [h.strip() for h in first_line.strip().split(delimiter)]

        if expected_columns:
            headers = expected_columns[: len(headers)]

        # Read remaining lines as rows
        for line in text_stream:
            stripped = line.strip()
            if not stripped:
                continue
            values = stripped.split(delimiter)
            row = {}
            for i, header in enumerate(headers):
                row[header] = values[i] if i < len(values) else ""
            yield row
    finally:
        text_stream.close()
