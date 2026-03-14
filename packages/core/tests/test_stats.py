"""Tests for arcticlens_core.stats."""

import pytest
from arcticlens_core.stats import (
    compute_aggregates,
    compute_percentiles,
    compute_stddev,
    compute_throughput,
)


class TestComputePercentiles:
    @pytest.mark.parametrize(
        "values,percentiles,expected",
        [
            ([100, 200, 300, 400, 500], [50], {"p50": 300.0}),
            ([100, 200, 300, 400, 500], [90], {"p90": 500.0}),
            (
                [100, 200, 300, 400, 500],
                [50, 90, 95, 99],
                {"p50": 300.0, "p90": 500.0, "p95": 500.0, "p99": 500.0},
            ),
            ([100], [50, 99], {"p50": 100.0, "p99": 100.0}),
            ([], [50], {"p50": 0.0}),
        ],
    )
    def test_percentiles(self, values, percentiles, expected):
        result = compute_percentiles(values, percentiles)
        assert result == expected

    def test_large_dataset(self):
        values = list(range(1, 1001))
        result = compute_percentiles(values, [50, 90, 95, 99])
        assert result["p50"] == 500.0
        assert result["p90"] == 900.0
        assert result["p95"] == 950.0
        assert result["p99"] == 990.0


class TestComputeStddev:
    @pytest.mark.parametrize(
        "values,mean,expected",
        [
            ([100, 100, 100], 100.0, 0.0),
            ([0, 10], 5.0, 5.0),
            ([], 0.0, 0.0),
            ([5], 5.0, 0.0),
        ],
    )
    def test_stddev(self, values, mean, expected):
        assert compute_stddev(values, mean) == pytest.approx(expected)


class TestComputeThroughput:
    def test_basic(self):
        timestamps = [1000.0, 2000.0, 3000.0, 4000.0, 5000.0]
        result = compute_throughput(timestamps, 5)
        assert result == pytest.approx(1.25)  # 5 / 4 seconds

    def test_insufficient_data(self):
        assert compute_throughput([], 0) is None
        assert compute_throughput([1000.0], 1) is None

    def test_zero_duration(self):
        assert compute_throughput([1000.0, 1000.0], 2) is None


class TestComputeAggregates:
    def test_basic(self):
        result = compute_aggregates([100, 200, 300, 400, 500], 1, 5, [50, 90, 95, 99])
        assert result["mean_ms"] == 300.0
        assert result["min_ms"] == 100.0
        assert result["max_ms"] == 500.0
        assert result["error_rate"] == pytest.approx(0.2)

    def test_empty(self):
        result = compute_aggregates([], 0, 0, [50, 90])
        assert result["mean_ms"] == 0.0
        assert result["error_rate"] == 0.0
