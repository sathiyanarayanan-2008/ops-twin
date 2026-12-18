# Operational Evidence Index (`docs/OPERATIONAL_EVIDENCE.md`)

All machine-readable evidence, Prometheus scrapes, screenshots, and measured benchmark artifacts are organized under `evidence/`:

## 1. Evidence Subdirectories
- **`evidence/deployment/`**: [deployment_smoke_results.json](file:///c:/Users/Administrator/Desktop/ops-twin/evidence/deployment/deployment_smoke_results.json)
- **`evidence/monitoring/`**: [prometheus_metrics_sample.txt](file:///c:/Users/Administrator/Desktop/ops-twin/evidence/monitoring/prometheus_metrics_sample.txt)
- **`evidence/benchmarks/`**: [performance_summary.json](file:///c:/Users/Administrator/Desktop/ops-twin/evidence/benchmarks/performance_summary.json), [optimization_comparison.json](file:///c:/Users/Administrator/Desktop/ops-twin/evidence/benchmarks/optimization_comparison.json), [latency_experiment.svg](file:///c:/Users/Administrator/Desktop/ops-twin/evidence/benchmarks/latency_experiment.svg), [http503_experiment.svg](file:///c:/Users/Administrator/Desktop/ops-twin/evidence/benchmarks/http503_experiment.svg), [percentile_comparison.svg](file:///c:/Users/Administrator/Desktop/ops-twin/evidence/benchmarks/percentile_comparison.svg)
- **`evidence/incidents/`**: [experiment_latency_results.json](file:///c:/Users/Administrator/Desktop/ops-twin/evidence/incidents/experiment_latency_results.json), [experiment_http503_results.json](file:///c:/Users/Administrator/Desktop/ops-twin/evidence/incidents/experiment_http503_results.json), [operational_evidence_export.json](file:///c:/Users/Administrator/Desktop/ops-twin/evidence/incidents/operational_evidence_export.json), [operational_evidence_export.csv](file:///c:/Users/Administrator/Desktop/ops-twin/evidence/incidents/operational_evidence_export.csv)
- **`evidence/recovery/`**: [recovery_verification_records.json](file:///c:/Users/Administrator/Desktop/ops-twin/evidence/recovery/recovery_verification_records.json)
- **`evidence/security/`**: [security_scan_output.txt](file:///c:/Users/Administrator/Desktop/ops-twin/evidence/security/security_scan_output.txt)
- **`evidence/tests/`**: [pytest_output.txt](file:///c:/Users/Administrator/Desktop/ops-twin/evidence/tests/pytest_output.txt), [vitest_output.txt](file:///c:/Users/Administrator/Desktop/ops-twin/evidence/tests/vitest_output.txt), [playwright_test_output.txt](file:///c:/Users/Administrator/Desktop/ops-twin/evidence/tests/playwright_test_output.txt)
- **`evidence/screenshots/`**: 13 real Chromium captures (`01-landing.png` .. `12-settings.png`, `04b-digital-twin-3d.png`)

See [evidence/README.md](file:///c:/Users/Administrator/Desktop/ops-twin/evidence/README.md) for the consolidated Baseline vs Degraded vs Recovered comparison table.
