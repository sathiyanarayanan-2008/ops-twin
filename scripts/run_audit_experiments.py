"""
Complete Audit Reliability Experiments & Performance Benchmark Suite.

Executes BOTH controlled experiments against live isolated demonstration services:
1. Bounded latency_delay fault (13-step end-to-end reliability workflow)
2. Controlled http_503 fault (cascading failure + auto-incident + human-approved recovery)

Saves machine-readable JSON/CSV evidence and real measured SVG charts in `evidence/`.
"""

from datetime import UTC, datetime
import json
import math
import os
from pathlib import Path
import socket
import subprocess
import sys
import time

import httpx

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE_DIR = ROOT / "evidence"
GRAPHS_DIR = EVIDENCE_DIR / "benchmarks"
PYTHON = str(ROOT / "backend" / ".venv" / "Scripts" / "python.exe")
if not Path(PYTHON).exists():
    PYTHON = sys.executable


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def wait_healthy(url: str, timeout: float = 15.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            r = httpx.get(url, timeout=1.5)
            if r.status_code == 200:
                return
        except httpx.RequestError:
            pass
        time.sleep(0.2)
    raise RuntimeError(f"Service at {url} did not become healthy within {timeout}s")


def percentile(vals: list[float], p: float) -> float | None:
    if not vals:
        return None
    s = sorted(vals)
    if len(s) == 1:
        return round(s[0], 2)
    idx = (len(s) - 1) * (p / 100.0)
    lo, hi = math.floor(idx), math.ceil(idx)
    if lo == hi:
        return round(s[lo], 2)
    return round(s[lo] * (1 - (idx - lo)) + s[hi] * (idx - lo), 2)


def summarize_samples(samples: list[dict]) -> dict:
    lats = [s["latency_ms"] for s in samples if s.get("latency_ms") is not None]
    errs = [s["error_rate_pct"] for s in samples if s.get("error_rate_pct") is not None]
    cpus = [s["cpu_pct"] for s in samples if s.get("cpu_pct") is not None]
    mems = [s["memory_mb"] for s in samples if s.get("memory_mb") is not None]
    rps = [s["throughput_rps"] for s in samples if s.get("throughput_rps") is not None]
    ups = [s["is_up"] for s in samples]
    return {
        "sample_count": len(samples),
        "availability_pct": round((sum(1 for u in ups if u) / len(ups)) * 100.0, 2) if ups else None,
        "p50_latency_ms": percentile(lats, 50),
        "p95_latency_ms": percentile(lats, 95),
        "p99_latency_ms": percentile(lats, 99),
        "avg_latency_ms": round(sum(lats) / len(lats), 2) if lats else None,
        "avg_error_rate_pct": round(sum(errs) / len(errs), 2) if errs else None,
        "avg_throughput_rps": round(sum(rps) / len(rps), 3) if rps else None,
        "avg_cpu_pct": round(sum(cpus) / len(cpus), 2) if cpus else None,
        "avg_memory_mb": round(sum(mems) / len(mems), 2) if mems else None,
    }


def generate_bar_svg(title: str, subtitle: str, bars: list[tuple[str, float, str]], unit: str, out_path: Path) -> None:
    width, height = 760, 340
    max_val = max((v for _, v, _ in bars), default=1.0)
    if max_val <= 0:
        max_val = 1.0
    chart_top, chart_bottom = 85, 275
    chart_h = chart_bottom - chart_top
    bar_w = 110
    gap = (620 - len(bars) * bar_w) / max(1, len(bars) + 1)

    svg_parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" rx="16" fill="#060d1f"/>',
        f'<text x="36" y="38" fill="#f1f5f9" font-family="Segoe UI, Arial, sans-serif" font-size="18" font-weight="700">{title}</text>',
        f'<text x="36" y="60" fill="#94a3b8" font-family="Segoe UI, Arial, sans-serif" font-size="12">{subtitle}</text>',
        f'<line x1="70" y1="{chart_bottom}" x2="690" y2="{chart_bottom}" stroke="#334155" stroke-width="1.5"/>',
    ]

    for idx, (label, val, color) in enumerate(bars):
        x = 70 + gap * (idx + 1) + bar_w * idx
        bh = max(4.0, (val / max_val) * (chart_h - 20))
        y = chart_bottom - bh
        svg_parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w}" height="{bh:.1f}" rx="8" fill="{color}"/>')
        svg_parts.append(
            f'<text x="{x + bar_w / 2:.1f}" y="{y - 8:.1f}" text-anchor="middle" fill="#e2e8f0" '
            f'font-family="Segoe UI, Arial, sans-serif" font-size="13" font-weight="700">{val:.2f}{unit}</text>'
        )
        svg_parts.append(
            f'<text x="{x + bar_w / 2:.1f}" y="{chart_bottom + 22}" text-anchor="middle" fill="#cbd5e1" '
            f'font-family="Segoe UI, Arial, sans-serif" font-size="12">{label}</text>'
        )

    svg_parts.append("</svg>")
    out_path.write_text("\n".join(svg_parts), encoding="utf-8")


def run_experiment(
    http: httpx.Client,
    base_api: str,
    headers: dict[str, str],
    gw_url: str,
    target_service: dict,
    fault_type: str,
    intensity: float,
) -> dict:
    svc_id = target_service["id"]
    svc_slug = target_service["slug"]
    started_at = datetime.now(UTC).isoformat()
    print(f"[{fault_type}] Collecting 14 baseline samples on {svc_slug}...", flush=True)

    # Step 3: Collect 14 baseline telemetry samples (>= 12 required for learned MAD baseline)
    baseline_samples = []
    for _ in range(14):
        http.get(f"{gw_url}/api/orders")
        p = http.post(f"{base_api}/api/v1/monitoring/projects/1/poll", headers=headers)
        p.raise_for_status()
        svc_sample = next(s for s in p.json()["samples"] if s["service_id"] == svc_id)
        baseline_samples.append(svc_sample)

    print(f"[{fault_type}] Injecting bounded fault (intensity={intensity})...", flush=True)
    # Step 4: Inject bounded fault
    sim_resp = http.post(
        f"{base_api}/api/v1/simulations/projects/1/start",
        headers=headers,
        json={
            "service_id": svc_id,
            "fault_type": fault_type,
            "intensity": intensity,
            "duration_seconds": 60,
            "notes": f"Audit experiment: {fault_type} on {svc_slug}",
        },
    )
    sim_resp.raise_for_status()
    sim = sim_resp.json()

    # Collect 5 degraded polls (+ gateway traffic so upstream errors propagate cleanly)
    degraded_samples = []
    for _ in range(5):
        try:
            http.get(f"{gw_url}/api/orders")
        except httpx.RequestError:
            pass
        p = http.post(f"{base_api}/api/v1/monitoring/projects/1/poll", headers=headers)
        p.raise_for_status()
        svc_sample = next(s for s in p.json()["samples"] if s["service_id"] == svc_id)
        degraded_samples.append(svc_sample)

    # Step 5 & 6: Anomaly detection + Automatic incident creation
    t_anom0 = time.perf_counter()
    anom_resp = http.post(f"{base_api}/api/v1/anomalies/projects/1/detect", headers=headers)
    anom_resp.raise_for_status()
    anomaly_detection_ms = round((time.perf_counter() - t_anom0) * 1000.0, 2)

    svc_anom = next(r for r in anom_resp.json()["results"] if r["service_id"] == svc_id)
    auto_incident_id = svc_anom.get("auto_incident_id")
    assert auto_incident_id is not None, f"Expected auto-created incident for {fault_type}, got {svc_anom}"
    print(f"[{fault_type}] Auto-created incident #{auto_incident_id}; running 6-agent investigation...", flush=True)

    # Step 7: Run 6-agent AI-assisted root cause analysis
    t_inv0 = time.perf_counter()
    inv_resp = http.post(f"{base_api}/api/v1/incidents/{auto_incident_id}/investigate", headers=headers)
    inv_resp.raise_for_status()
    investigation_ms = round((time.perf_counter() - t_inv0) * 1000.0, 2)
    inv_data = inv_resp.json()

    # Step 8: Visualize affected dependencies via Digital Twin
    twin_resp = http.get(
        f"{base_api}/api/v1/twin/projects/1/propagate?origin_service_id={svc_id}",
        headers=headers,
    )
    twin_resp.raise_for_status()
    propagation = twin_resp.json()

    # Step 9 & 10: Generate recovery recommendation & enforce human approval gate
    prop_resp = http.post(
        f"{base_api}/api/v1/recovery/projects/1/propose",
        headers=headers,
        json={
            "service_id": svc_id,
            "incident_id": auto_incident_id,
            "action_type": "disable_simulated_fault",
            "reason": f"Clear verified {fault_type} fault after 6-agent investigation",
            "rollback_plan": "Re-verify /health and /metrics endpoints if errors persist",
        },
    )
    prop_resp.raise_for_status()
    approval_id = prop_resp.json()["id"]

    # Confirm unapproved execution is strictly rejected (403)
    blocked = http.post(f"{base_api}/api/v1/recovery/approvals/{approval_id}/execute", headers=headers)
    assert blocked.status_code == 403

    # Human approval
    dec_resp = http.post(
        f"{base_api}/api/v1/recovery/approvals/{approval_id}/decide",
        headers=headers,
        json={"decision": "approved", "comment": "Approved by SRE audit script"},
    )
    dec_resp.raise_for_status()

    # Step 11 & 12: Execute fault clear & verify recovery
    t_rec0 = time.perf_counter()
    exec_resp = http.post(f"{base_api}/api/v1/recovery/approvals/{approval_id}/execute", headers=headers)
    exec_resp.raise_for_status()
    recovery_ms = round((time.perf_counter() - t_rec0) * 1000.0, 2)
    exec_data = exec_resp.json()

    # Step 13: Collect 10 post-recovery polls & confirm cleanup
    recovered_samples = []
    for _ in range(10):
        http.get(f"{gw_url}/api/orders")
        p = http.post(f"{base_api}/api/v1/monitoring/projects/1/poll", headers=headers)
        p.raise_for_status()
        svc_sample = next(s for s in p.json()["samples"] if s["service_id"] == svc_id)
        recovered_samples.append(svc_sample)

    sims_after = http.get(f"{base_api}/api/v1/simulations/projects/1", headers=headers).json()
    active_after = [s for s in sims_after if s["status"] == "active"]
    assert len(active_after) == 0, f"Active simulations remained after cleanup: {active_after}"
    print(f"[{fault_type}] Completed & verified recovery.", flush=True)

    base_summary = summarize_samples(baseline_samples)
    deg_summary = summarize_samples(degraded_samples)
    rec_summary = summarize_samples(recovered_samples)

    return {
        "experiment": fault_type,
        "target_service": svc_slug,
        "started_at": started_at,
        "completed_at": datetime.now(UTC).isoformat(),
        "simulation_id": sim["id"],
        "anomalies_detected": svc_anom["anomalies"],
        "auto_incident_id": auto_incident_id,
        "investigation_mode": inv_data["incident"]["investigation_mode"],
        "agent_count": len(inv_data["agent_runs"]),
        "affected_services_in_twin": [s["slug"] for s in propagation["impacted_services"]],
        "approval_id": approval_id,
        "unapproved_execution_blocked_status": blocked.status_code,
        "recovery_verified": exec_data["verification_passed"],
        "stage_timings_ms": {
            "anomaly_detection_ms": anomaly_detection_ms,
            "investigation_ms": investigation_ms,
            "recovery_ms": recovery_ms,
        },
        "baseline": base_summary,
        "degraded": deg_summary,
        "recovered": rec_summary,
        "raw_samples": {
            "baseline": baseline_samples,
            "degraded": degraded_samples,
            "recovered": recovered_samples,
        },
    }


def main() -> int:
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    GRAPHS_DIR.mkdir(parents=True, exist_ok=True)

    db_port = free_port()
    wrk_port = free_port()
    gw_port = free_port()
    api_port = free_port()

    audit_db = ROOT / "backend" / "audit_experiment.sqlite"
    if audit_db.exists():
        audit_db.unlink()

    env = os.environ.copy()
    env["LAB_DB_SERVICE_URL"] = f"http://127.0.0.1:{db_port}"
    env["LAB_WORKER_URL"] = f"http://127.0.0.1:{wrk_port}"
    env["LAB_GATEWAY_URL"] = f"http://127.0.0.1:{gw_port}"
    env["API_PORT"] = str(api_port)
    env["DATABASE_URL"] = f"sqlite:///{audit_db.as_posix()}"
    env["ENVIRONMENT"] = "test"
    env["AI_PROVIDER"] = "none"
    env["RATE_LIMIT_PER_MINUTE"] = "2000"
    env["RECOVERY_COOLDOWN_SECONDS"] = "1"

    procs: list[subprocess.Popen] = []
    try:
        procs.append(
            subprocess.Popen(
                [PYTHON, "-m", "uvicorn", "lab_services.db_service:app", "--host", "127.0.0.1", "--port", str(db_port)],
                cwd=str(ROOT), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
        )
        procs.append(
            subprocess.Popen(
                [PYTHON, "-m", "uvicorn", "lab_services.backend_worker:app", "--host", "127.0.0.1", "--port", str(wrk_port)],
                cwd=str(ROOT), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
        )
        procs.append(
            subprocess.Popen(
                [PYTHON, "-m", "uvicorn", "lab_services.api_gateway:app", "--host", "127.0.0.1", "--port", str(gw_port)],
                cwd=str(ROOT), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
        )
        procs.append(
            subprocess.Popen(
                [PYTHON, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(api_port)],
                cwd=str(ROOT / "backend"), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
        )

        wait_healthy(f"http://127.0.0.1:{db_port}/health")
        wait_healthy(f"http://127.0.0.1:{wrk_port}/health")
        wait_healthy(f"http://127.0.0.1:{gw_port}/health")
        wait_healthy(f"http://127.0.0.1:{api_port}/ready")

        base_api = f"http://127.0.0.1:{api_port}"
        gw_url = f"http://127.0.0.1:{gw_port}"

        with httpx.Client(trust_env=False, timeout=30.0) as http:
            login = http.post(
                f"{base_api}/api/v1/auth/login",
                json={"email": "operator@opstwin.dev", "password": "OpsTwinOps!2026"},
            )
            login.raise_for_status()
            headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

            svcs = http.get(f"{base_api}/api/v1/projects/1/services", headers=headers).json()
            gw_svc = next(s for s in svcs if s["slug"] == "lab-api-gateway")
            db_svc = next(s for s in svcs if s["slug"] == "lab-db-service")

            # Experiment 1: Bounded Latency Fault on lab-api-gateway
            exp_lat = run_experiment(http, base_api, headers, gw_url, gw_svc, "latency_delay", 2.0)
            (EVIDENCE_DIR / "incidents" / "experiment_latency_results.json").write_text(json.dumps(exp_lat, indent=2), encoding="utf-8")

            # Experiment 2: Controlled HTTP 503 Fault on lab-db-service (tests cascading twin blast radius)
            exp_503 = run_experiment(http, base_api, headers, gw_url, db_svc, "http_503", 1.0)
            (EVIDENCE_DIR / "incidents" / "experiment_http503_results.json").write_text(json.dumps(exp_503, indent=2), encoding="utf-8")

            # Fetch analytics & operational evidence exports
            analytics = http.get(f"{base_api}/api/v1/analytics/projects/1", headers=headers).json()
            ev_json = http.get(f"{base_api}/api/v1/evidence/projects/1/export/json", headers=headers).text
            ev_csv = http.get(f"{base_api}/api/v1/evidence/projects/1/export/csv", headers=headers).text

        (EVIDENCE_DIR / "incidents" / "operational_evidence_export.json").write_text(ev_json, encoding="utf-8")
        (EVIDENCE_DIR / "incidents" / "operational_evidence_export.csv").write_text(ev_csv, encoding="utf-8")

        perf_summary = {
            "generated_at_utc": datetime.now(UTC).isoformat(),
            "analytics": analytics,
            "latency_experiment_summary": {k: v for k, v in exp_lat.items() if k != "raw_samples"},
            "http503_experiment_summary": {k: v for k, v in exp_503.items() if k != "raw_samples"},
        }
        (EVIDENCE_DIR / "benchmarks" / "performance_summary.json").write_text(json.dumps(perf_summary, indent=2), encoding="utf-8")

        # Generate real measured SVG graphs
        generate_bar_svg(
            "Experiment 1: Bounded Latency Fault (lab-api-gateway)",
            f"Mean HTTP Latency (ms) | n={exp_lat['baseline']['sample_count']} base, {exp_lat['degraded']['sample_count']} deg, {exp_lat['recovered']['sample_count']} rec",
            [
                ("Baseline", exp_lat["baseline"]["avg_latency_ms"] or 0.0, "#22d3ee"),
                ("During Fault", exp_lat["degraded"]["avg_latency_ms"] or 0.0, "#f43f5e"),
                ("Recovered", exp_lat["recovered"]["avg_latency_ms"] or 0.0, "#10b981"),
            ],
            " ms",
            GRAPHS_DIR / "latency_experiment.svg",
        )
        generate_bar_svg(
            "Experiment 2: Controlled HTTP 503 Fault (lab-db-service)",
            f"Measured Service Availability (%) | n={exp_503['baseline']['sample_count']} base, {exp_503['degraded']['sample_count']} deg, {exp_503['recovered']['sample_count']} rec",
            [
                ("Baseline", exp_503["baseline"]["availability_pct"] or 0.0, "#22d3ee"),
                ("During 503 Fault", exp_503["degraded"]["availability_pct"] or 0.0, "#f43f5e"),
                ("Recovered", exp_503["recovered"]["availability_pct"] or 0.0, "#10b981"),
            ],
            "%",
            GRAPHS_DIR / "http503_experiment.svg",
        )
        generate_bar_svg(
            "Control Plane Service Latency Percentiles (Overall)",
            f"Measured across {analytics['summary']['total_samples']} live telemetry samples",
            [
                ("P50", analytics["summary"]["p50_latency_ms"] or 0.0, "#22d3ee"),
                ("P95", analytics["summary"]["p95_latency_ms"] or 0.0, "#3b82f6"),
                ("P99", analytics["summary"]["p99_latency_ms"] or 0.0, "#8b5cf6"),
            ],
            " ms",
            GRAPHS_DIR / "percentile_comparison.svg",
        )

        print(json.dumps({
            "latency_experiment": {k: v for k, v in exp_lat.items() if k != "raw_samples"},
            "http503_experiment": {k: v for k, v in exp_503.items() if k != "raw_samples"},
            "analytics_summary": analytics["summary"],
        }, indent=2))
        return 0
    finally:
        for p in procs:
            p.terminate()
        for p in procs:
            try:
                p.wait(timeout=5)
            except subprocess.TimeoutExpired:
                p.kill()
        if audit_db.exists():
            try:
                audit_db.unlink()
            except OSError:
                pass


if __name__ == "__main__":
    raise SystemExit(main())
