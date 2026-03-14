"""Deterministic statistics computation — no external dependencies."""

from __future__ import annotations

import math


def compute_percentiles(sorted_values: list[float], percentile_list: list[int]) -> dict[str, float]:
    """Compute exact percentiles from a pre-sorted list of values.

    Uses the 'nearest rank' method for exact results.
    """
    n = len(sorted_values)
    if n == 0:
        return {f"p{p}": 0.0 for p in percentile_list}

    result: dict[str, float] = {}
    for p in percentile_list:
        rank = math.ceil(p / 100.0 * n) - 1
        rank = max(0, min(rank, n - 1))
        result[f"p{p}"] = float(sorted_values[rank])
    return result


def compute_stddev(values: list[float], mean: float) -> float:
    """Compute population standard deviation."""
    n = len(values)
    if n <= 1:
        return 0.0
    variance = sum((v - mean) ** 2 for v in values) / n
    return math.sqrt(variance)


def compute_throughput(
    timestamps: list[float],
    count: int,
) -> float | None:
    """Compute requests per second from timestamps.

    Returns None if insufficient data.
    """
    if len(timestamps) < 2:
        return None
    duration_s = (max(timestamps) - min(timestamps)) / 1000.0  # timestamps in ms
    if duration_s <= 0:
        return None
    return count / duration_s


def compute_aggregates(
    elapsed_values: list[float],
    error_count: int,
    total_count: int,
    percentile_list: list[int],
) -> dict:
    """Compute full aggregate metrics from elapsed values.

    Returns dict with: mean, min, max, stddev, percentiles, error_rate, tail_gap.
    """
    if not elapsed_values:
        return {
            "mean_ms": 0.0,
            "min_ms": 0.0,
            "max_ms": 0.0,
            "stddev_ms": 0.0,
            "percentiles": {f"p{p}": 0.0 for p in percentile_list},
            "error_rate": 0.0,
            "tail_gap_ms": 0.0,
        }

    sorted_values = sorted(elapsed_values)
    mean = sum(sorted_values) / len(sorted_values)
    percentiles = compute_percentiles(sorted_values, percentile_list)

    p95 = percentiles.get("p95", 0.0)
    p50 = percentiles.get("p50", 0.0)

    return {
        "mean_ms": mean,
        "min_ms": float(sorted_values[0]),
        "max_ms": float(sorted_values[-1]),
        "stddev_ms": compute_stddev(sorted_values, mean),
        "percentiles": percentiles,
        "error_rate": error_count / total_count if total_count > 0 else 0.0,
        "tail_gap_ms": p95 - p50,
    }
