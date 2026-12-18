# OpsTwin AI Operational Evidence Package (`evidence/`)

This directory contains authentic, machine-generated logs, test outputs, Prometheus scrapes, screenshots, and measured benchmark artifacts produced during the OpsTwin AI production-readiness audit.

## Folder Structure
- **`deployment/`**: [deployment_smoke_results.json](deployment/deployment_smoke_results.json) (staging-equivalent HTTP `/health`, `/ready`, frontend `:3000/`, auth, monitoring, twin, and investigation checks)
- **`monitoring/`**: [prometheus_metrics_sample.txt](monitoring/prometheus_metrics_sample.txt) (live `/metrics` exposition scrape)
- **`benchmarks/`**: [performance_summary.json](benchmarks/performance_summary.json), [optimization_comparison.json](benchmarks/optimization_comparison.json), [opt_before.json](benchmarks/opt_before.json), [opt_after.json](benchmarks/opt_after.json), and SVG charts ([latency_experiment.svg](benchmarks/latency_experiment.svg), [http503_experiment.svg](benchmarks/http503_experiment.svg), [percentile_comparison.svg](benchmarks/percentile_comparison.svg))
- **`incidents/`**: [experiment_latency_results.json](incidents/experiment_latency_results.json), [experiment_http503_results.json](incidents/experiment_http503_results.json), [operational_evidence_export.json](incidents/operational_evidence_export.json), [operational_evidence_export.csv](incidents/operational_evidence_export.csv)
- **`recovery/`**: [recovery_verification_records.json](recovery/recovery_verification_records.json) (human approval records & pre/post verification snapshots)
- **`security/`**: [security_scan_output.txt](security/security_scan_output.txt) (static secret & shell/eval scan across 71 source files)
- **`tests/`**: [pytest_output.txt](tests/pytest_output.txt), [vitest_output.txt](tests/vitest_output.txt), [playwright_test_output.txt](tests/playwright_test_output.txt)
- **`screenshots/`**: 13 real Chromium captures (`01-landing.png` through `12-settings.png` + `04b-digital-twin-3d.png`)

## Healthy Baseline vs Degraded vs Recovered Comparison

**Methodology**: Controlled faults were injected exclusively into isolated local lab microservices (`lab-api-gateway`, `lab-backend-worker`, `lab-db-service`) via `scripts/run_audit_experiments.py` after establishing `n = 14` baseline samples (`>= 12` required for MAD baseline). Severe anomalies auto-created incidents, triggered 6-agent `deterministic_rules` investigation (no external LLM key configured), blocked unapproved execution (`HTTP 403`), and required explicit approval before clearing faults and collecting `n = 10` recovery samples.

| Experiment | Window (UTC) | Phase & Sample Size | Availability | P50 Latency | P95 Latency | P99 Latency | Error Rate | CPU / Mem |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Exp 1: `latency_delay` (`lab-api-gateway`, intensity 2.0)** | `2026-12-18T03:45:57Z` → `03:48:39Z` | Baseline (`n=14`) | 100.0% | 42.95 ms | 57.25 ms | 67.15 ms | 0.0% | 13.66% / 60.84 MB |
| | | Degraded (`n=5`) | 100.0% | 742.11 ms | 742.98 ms | 743.06 ms | 0.0% | 14.34% / 62.52 MB |
| | | Recovered (`n=10`) | 100.0% | 38.33 ms | 43.08 ms | 43.38 ms | 0.0% | 15.74% / 63.66 MB |
| **Exp 2: `http_503` (`lab-db-service`, intensity 1.0)** | `2026-12-18T03:48:39Z` → `03:50:56Z` | Baseline (`n=14`) | 100.0% | 43.87 ms | 57.41 ms | 61.86 ms | 0.0% | 0.61% / 56.24 MB |
| | | Degraded (`n=5`) | 0.0% | 33.79 ms | 37.12 ms | 37.30 ms | 21.33% | 0.42% / 56.85 MB |
| | | Recovered (`n=10`) | 100.0% | 35.10 ms | 41.35 ms | 42.19 ms | 0.0% | 0.70% / 56.65 MB |
