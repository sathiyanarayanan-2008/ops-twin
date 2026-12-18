# Incident Case Studies — Controlled Reliability Experiments (`docs/INCIDENT_CASE_STUDY.md`)

All timestamps, sample counts, anomaly scores, and recovery metrics below come from real execution of `scripts/run_audit_experiments.py` against the 3 isolated lab microservices (`lab-api-gateway`, `lab-backend-worker`, `lab-db-service`). Full raw JSON records are preserved in [experiment_latency_results.json](file:///c:/Users/Administrator/Desktop/ops-twin/evidence/experiment_latency_results.json) and [experiment_http503_results.json](file:///c:/Users/Administrator/Desktop/ops-twin/evidence/experiment_http503_results.json).

---

## Case Study 1: Bounded Latency Fault on `lab-api-gateway`
- **Window (UTC)**: `2026-12-18T03:45:57.504105+00:00` → `2026-12-18T03:48:39.771878+00:00`
- **Simulation ID**: `1` (`fault_type = latency_delay`, `intensity = 2.0`, bounded duration `60s`)

1. **Baseline Establishment**: Collected `14` healthy HTTP polls (`P50 = 42.95 ms`, `P95 = 57.25 ms`, `100.0%` availability, `0.0%` error rate).
2. **Fault Injection**: Triggered bounded `latency_delay` (`intensity=2.0`) on allowlisted `lab-api-gateway`. Across `5` degraded polls, latency rose to `P50 = 742.11 ms` (`P99 = 743.06 ms`).
3. **Anomaly Detection & Automatic Incident**: MAD robust z-score engine ran in `46.68 ms`, flagged `latency_ms` (`observed=742.05 ms` vs `baseline_median=45.24 ms`, `z_score = +88.01`, `confidence = 0.98`, `severity = critical`), and **automatically opened Incident `#1`**.
4. **6-Agent Investigation (`74.25 ms`)**: All 6 agents (`Observer`, `Detective`, `Impact`, `Recovery`, `FinOps`, `Verification`) ran in explicitly labeled `deterministic_rules` mode (no external LLM key provisioned), correlating Simulation `#1` and identifying `disable_simulated_fault` as the recommended allowlisted remediation.
5. **Digital Twin Blast Radius**: Reverse dependency traversal identified `["lab-api-gateway", "opstwin-control-api"]`.
6. **Human-Approved Recovery (`3794.26 ms`)**:
   - Unapproved execution of Approval `#1` was rejected with `HTTP 403 Forbidden`.
   - Operator approved remediation (`approved`) and executed fault clear.
   - Post-check verification confirmed `recovery_verified = true` and `0` active simulations remaining.
7. **Post-Recovery Telemetry (`n=10`)**: Latency restored to `P50 = 38.33 ms`, `P95 = 43.08 ms`, `mean = 30.49 ms` (a **95.9%** mean latency reduction from the `741.96 ms` degraded state).

---

## Case Study 2: Cascading HTTP 503 Outage on `lab-db-service`
- **Window (UTC)**: `2026-12-18T03:48:39.775129+00:00` → `2026-12-18T03:50:56.818685+00:00`
- **Simulation ID**: `2` (`fault_type = http_503`, `intensity = 1.0`, bounded duration `60s`)

1. **Baseline Establishment (`n=14`)**: `100.0%` availability, `0.0%` error rate, `P50 = 43.87 ms`, `throughput = 0.698 rps`.
2. **Fault Injection (`n=5`)**: `lab-db-service` returned `HTTP 503`, dropping service availability to `0.0%` and raising measured error rate to `21.33%` (`33.33%` rolling peak at detection).
3. **Anomaly Detection & Auto-Incident (`44.92 ms`)**: Detected `2` critical anomalies (`availability` z-score `-6.0`, confidence `0.97`; `error_rate_pct` z-score `+33.33`, confidence `0.98`) and **automatically opened Incident `#4`**.
4. **Digital Twin Cascading Impact**: Reverse dependency traversal flagged all 4 topology nodes: `["lab-db-service", "lab-api-gateway", "lab-backend-worker", "opstwin-control-api"]`.
5. **Human-Approved Recovery (`2027.94 ms`)**: Unapproved execution blocked (`403`); operator approved Approval `#2`, executed `disable_simulated_fault`, cleared active simulation, and verified `recovery_verified = true`.
6. **Post-Recovery Telemetry (`n=10`)**: Availability restored from `0.0%` to `100.0%`, error rate returned to `0.0%`, and `P50 = 35.10 ms`.
