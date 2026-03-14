# ArcticLens Comparison Report

**Run:** `packages/jtl/examples/baseline.jtl`  
**Baseline:** `packages/jtl/examples/current.jtl`  
**Trace ID:** `140326143309-92b7b333`

### How to Read Deltas

| Metric | + (positive) | - (negative) |
|--------|-------------|-------------|
| Response time (mean, p50, p90, p95, p99) | Slower than baseline (regression) | Faster than baseline (improvement) |
| Error rate | More errors than baseline (regression) | Fewer errors than baseline (improvement) |
| Throughput (rps) | Higher throughput (improvement) | Lower throughput (regression) |

## Top Regressions

No regressions detected.

## Top Improvements

| Label | p95_ms | error_rate | throughput_rps | p99_ms |
|-------|------ | ------ | ------ | ------|
| GET /api/users | -30.0% | +0.0% | +0.0% | -30.0% |
| POST /api/orders | -93.3% | -50.0% | +0.0% | -93.3% |
| GET /api/health | -16.7% | +0.0% | +0.0% | -16.7% |
| GET /api/products | -21.4% | +0.0% | +0.0% | -21.4% |

---
**RESULT: PASSED**
