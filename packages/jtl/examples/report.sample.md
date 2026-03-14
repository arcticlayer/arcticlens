# ArcticLens JTL Analysis Report

**File:** `packages/jtl/examples/sample.jtl`  
**Trace ID:** `golden000000`
**Version:** 0.1.0

## Overall Summary

| Metric | Value |
|--------|-------|
| Total Requests | 15 |
| Total Errors | 2 |
| Error Rate | 13.33% |
| Mean (ms) | 665.3 |
| Min (ms) | 75.0 |
| Max (ms) | 4500.0 |
| Std Dev (ms) | 1274.2 |
| P50 (ms) | 180.0 |
| P90 (ms) | 3200.0 |
| P95 (ms) | 4500.0 |
| P99 (ms) | 4500.0 |
| Throughput (rps) | 10.7 |
| Duration (s) | 1.4 |

## Per-Label Metrics

| Label | Count | Errors | Error Rate | Mean (ms) | P50 | P90 | P95 | P99 | Throughput |
|-------|-------|--------|------------|-----------|------|------|------|------|------------|
| GET /api/health | 3 | 0 | 0.00% | 81.7 | 80.0 | 90.0 | 90.0 | 90.0 | 3.8 |
| GET /api/products | 2 | 0 | 0.00% | 265.0 | 250.0 | 280.0 | 280.0 | 280.0 | 5.0 |
| GET /api/users | 6 | 0 | 0.00% | 142.5 | 120.0 | 200.0 | 200.0 | 200.0 | 5.0 |
| POST /api/orders | 4 | 2 | 50.00% | 2087.5 | 350.0 | 4500.0 | 4500.0 | 4500.0 | 4.4 |

## Findings

- **CRITICAL** **[GATE]**: `high_error_rate` (label: `POST /api/orders`) — error_rate = 0.5000 >= 0.05
- **MAJOR**: `slow_p95` (label: `POST /api/orders`) — p95_ms = 4500.0000 >= 3000.0

---
**RESULT: FAILED** — One or more gating rules triggered.
