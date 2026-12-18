# Performance Benchmarks (`docs/PERFORMANCE_BENCHMARKS.md`)

All measurements below were collected from live execution of `scripts/run_audit_experiments.py` against the running OpsTwin FastAPI control plane and all three isolated demonstration microservices (`lab-api-gateway`, `lab-backend-worker`, `lab-db-service`). Machine-readable evidence is stored in [performance_summary.json](file:///c:/Users/Administrator/Desktop/ops-twin/evidence/benchmarks/performance_summary.json).

---

## 1. Aggregate Control Plane Telemetry (`n = 240` Samples)
- **Overall Availability**: `97.08%` (reflects intentional `http_503` degradation window)
- **P50 Response Latency**: `40.27 ms`
- **P95 Response Latency**: `77.76 ms`
- **P99 Response Latency**: `742.41 ms` (driven by bounded `latency_delay` fault window)
- **Mean API Error Rate**: `2.73%`

![Overall Percentile Comparison](../evidence/benchmarks/percentile_comparison.svg)

---

## 2. Experiment 1: Bounded Latency Fault (`latency_delay` on `lab-api-gateway`)

| Metric | Baseline (`n=14`) | Degraded (`n=5`) | Post-Recovery (`n=10`) |
| :--- | :---: | :---: | :---: |
| **Availability (%)** | 100.0% | 100.0% | 100.0% |
| **P50 Latency (ms)** | 42.95 ms | 742.11 ms | 38.33 ms |
| **P95 Latency (ms)** | 57.25 ms | 742.98 ms | 43.08 ms |
| **P99 Latency (ms)** | 67.15 ms | 743.06 ms | 43.38 ms |
| **Mean Latency (ms)** | 42.80 ms | 741.96 ms | 30.49 ms |
| **Error Rate (%)** | 0.0% | 0.0% | 0.0% |
| **Throughput (RPS)** | 0.245 rps | 0.340 rps | 0.387 rps |
| **Process CPU (%)** | 13.66% | 14.34% | 15.74% |
| **Process Memory (MB)** | 60.84 MB | 62.52 MB | 63.66 MB |

- **Anomaly Detection Duration**: `46.68 ms` (detected `z-score = +88.01`, confidence `0.98`)
- **6-Agent Investigation Duration (`deterministic_rules`)**: `74.25 ms`
- **Recovery Execution + Verification Duration**: `3794.26 ms` (`verification_passed = true`)

![Latency Fault Experiment Graph](../evidence/benchmarks/latency_experiment.svg)

---

## 3. Experiment 2: Controlled HTTP 503 Fault (`http_503` on `lab-db-service`)

| Metric | Baseline (`n=14`) | Degraded (`n=5`) | Post-Recovery (`n=10`) |
| :--- | :---: | :---: | :---: |
| **Availability (%)** | 100.0% | 0.0% | 100.0% |
| **P50 Latency (ms)** | 43.87 ms | 33.79 ms | 35.10 ms |
| **P95 Latency (ms)** | 57.41 ms | 37.12 ms | 41.35 ms |
| **P99 Latency (ms)** | 61.86 ms | 37.30 ms | 42.19 ms |
| **Mean Latency (ms)** | 41.72 ms | 32.81 ms | 32.80 ms |
| **Error Rate (%)** | 0.0% | 21.33% (33.33% peak) | 0.0% |
| **Throughput (RPS)** | 0.698 rps | 0.550 rps | 0.618 rps |
| **Process CPU (%)** | 0.61% | 0.42% | 0.70% |
| **Process Memory (MB)** | 56.24 MB | 56.85 MB | 56.65 MB |

- **Anomaly Detection Duration**: `44.92 ms` (`availability` z-score `-6.0`, `error_rate_pct` z-score `+33.33`)
- **6-Agent Investigation Duration (`deterministic_rules`)**: `34.26 ms`
- **Recovery Execution + Verification Duration**: `2027.94 ms` (`verification_passed = true`)

![HTTP 503 Experiment Graph](../evidence/benchmarks/http503_experiment.svg)

> **Availability & External LLM Latency Note**: External LLM inference latency is marked **unavailable** in this benchmark because `GEMINI_API_KEY` and `OPENAI_API_KEY` were not configured (`deterministic_rules` engine timings are reported above).

---

## 4. Before vs After Performance & Resource Optimization (`scripts/benchmark_optimization.py`)

Measured across identical local 4-service workloads (`n = 10` full project poll cycles, `n = 20` Digital Twin graph builds, and 6-agent investigation context serialization):

| Optimization Target | Before | After | Measured Change | Engineering Cause |
| :--- | :---: | :---: | :---: | :--- |
| **Concurrent Project Polling (`poll_avg_ms`, `n=10`)** | 2367.47 ms | 1121.51 ms | **-52.63%** (`2.11x` faster) | Switched sequential per-service polling to `asyncio.gather` + shared `httpx.AsyncClient` + single DB batch commit (`monitor.py`) |
| **Tail Project Poll Latency (`poll_max_ms`, `n=10`)** | 3551.58 ms | 1271.63 ms | **-64.20%** | Eliminated per-service HTTP connection setup & sequential DB commits |
| **6-Agent Context Payload (`bytes` / est. tokens)** | 7128 B (~1782 tok) | 3056 B (~764 tok) | **-57.13%** | Added `_build_agent_context_slice()` so each agent receives only role-relevant telemetry + duplicate-run cache (`agents.py`) |
| **Digital Twin Graph SQL Queries (`n=20`)** | 10 queries (`2N+2`) | 4 queries (`O(1)`) | **-60% SQL round-trips** | Replaced N+1 per-service queries with `MAX(id)` & `GROUP BY` bulk queries (`twin.py`, `monitoring.py`) |

> **Resource vs Cost Distinction**: The `-57.13%` token payload reduction and `-52.63%` polling time improvement are **measured engineering resource improvements**. No cloud billing invoice data is attached, so monetary cost impact is not claimed as measured savings.
