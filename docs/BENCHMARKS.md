# Controlled Reliability Benchmarks (`docs/BENCHMARKS.md`)

## Benchmark Methodology
Executed via `scripts/run_benchmark.py` (which invokes `POST /api/v1/evidence/projects/1/benchmark` against live isolated microservices `lab-api-gateway`, `lab-backend-worker`, and `lab-db-service`):
1. Start healthy demonstration microservices and OpsTwin FastAPI backend on ephemeral local ports.
2. Collect **5 baseline HTTP telemetry polls** (`benchmark_baseline`).
3. Inject a bounded **`latency_delay`** fault (`intensity=1.5`, `duration_seconds=20`) into `lab-api-gateway`.
4. Collect **4 degraded HTTP telemetry polls** (`benchmark_degraded`) and run MAD robust z-score anomaly detection.
5. Open an incident and execute the **6-agent investigation pipeline** (`deterministic_rules` mode when no LLM key is configured).
6. Submit a recovery proposal (`disable_simulated_fault`), record explicit **operator approval**, and execute remediation with post-check verification.
7. Collect **5 post-recovery HTTP telemetry polls** (`benchmark_recovered`) and compare baseline, degraded, and recovered measurements.

## Measured Results (Actual Run Output)
- **Execution Timestamp (UTC)**: `2026-12-17T14:21:47.433720+00:00`
- **Total Sample Size**: `n = 14` live HTTP polls (`5` baseline + `4` degraded + `5` recovered)
- **Anomalies Detected**: `1` statistical anomaly alert triggered during degraded window
- **Verification Passed**: `true`

| Phase | Sample Count | Avg Latency (ms) | Max Latency (ms) | Availability (%) | Mean Error Rate (%) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Baseline (Healthy)** | 5 | 35.65 | 42.94 | 100.0% | 0.0% |
| **Degraded (Bounded Latency Fault)** | 4 | 562.48 | 573.75 | 100.0% | 0.0% |
| **Post-Recovery (Verified)** | 5 | 35.41 | 41.15 | 100.0% | 0.0% |

- **Measured Latency Recovery**: **93.7%** latency reduction from degraded state (`562.48 ms` -> `35.41 ms`), restoring response time to baseline (`35.65 ms`).

> **Note on Reproducibility**: Re-run `backend\.venv\Scripts\python.exe scripts\run_benchmark.py` at any time to reproduce a live timestamped benchmark run and persist results into the Operational Evidence Center.
