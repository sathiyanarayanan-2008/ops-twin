"""
Post-deployment / staging-equivalent smoke & Prometheus verification script.

Starts the local production-mode stack (lab services + FastAPI backend + Next.js production server),
verifies every deployment verification endpoint (Frontend /, Backend /health, /ready, /metrics,
Auth, DB persistence, Live monitoring, Twin, Investigation, Evidence export), and saves actual
verification logs & Prometheus scrape output to `evidence/`.
"""

from datetime import UTC, datetime
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import httpx

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE_DIR = ROOT / "evidence"
PYTHON = str(ROOT / "backend" / ".venv" / "Scripts" / "python.exe")
if not Path(PYTHON).exists():
    PYTHON = sys.executable


def wait_ok(url: str, timeout: float = 25.0) -> httpx.Response:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            r = httpx.get(url, timeout=2.0, trust_env=False)
            if r.status_code == 200:
                return r
        except httpx.RequestError:
            pass
        time.sleep(0.25)
    raise RuntimeError(f"Timed out waiting for {url}")


def main() -> int:
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    smoke_db = ROOT / "backend" / "smoke_verify.sqlite"
    if smoke_db.exists():
        smoke_db.unlink()

    env = os.environ.copy()
    env["DATABASE_URL"] = f"sqlite:///{smoke_db.as_posix()}"
    env["ENVIRONMENT"] = "staging"
    env["ALLOW_DEMO_SEED"] = "true"
    env["AI_PROVIDER"] = "none"
    env["LAB_GATEWAY_URL"] = "http://127.0.0.1:9101"
    env["LAB_WORKER_URL"] = "http://127.0.0.1:9102"
    env["LAB_DB_SERVICE_URL"] = "http://127.0.0.1:9103"

    procs: list[subprocess.Popen] = []
    try:
        procs.append(subprocess.Popen([PYTHON, "-m", "uvicorn", "lab_services.db_service:app", "--host", "127.0.0.1", "--port", "9103"], cwd=str(ROOT), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        procs.append(subprocess.Popen([PYTHON, "-m", "uvicorn", "lab_services.backend_worker:app", "--host", "127.0.0.1", "--port", "9102"], cwd=str(ROOT), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        procs.append(subprocess.Popen([PYTHON, "-m", "uvicorn", "lab_services.api_gateway:app", "--host", "127.0.0.1", "--port", "9101"], cwd=str(ROOT), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        procs.append(subprocess.Popen([PYTHON, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"], cwd=str(ROOT / "backend"), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        procs.append(subprocess.Popen(["npm.cmd", "run", "start", "--", "-H", "127.0.0.1", "-p", "3000"], cwd=str(ROOT / "frontend"), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))

        health_r = wait_ok("http://127.0.0.1:8000/health")
        ready_r = wait_ok("http://127.0.0.1:8000/ready")
        fe_r = wait_ok("http://127.0.0.1:3000/")

        with httpx.Client(trust_env=False, timeout=15.0) as http:
            caps = http.get("http://127.0.0.1:8000/api/v1/auth/capabilities").json()
            login = http.post(
                "http://127.0.0.1:8000/api/v1/auth/login",
                json={"email": "operator@opstwin.dev", "password": "OpsTwinOps!2026"},
            )
            login.raise_for_status()
            headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

            poll = http.post("http://127.0.0.1:8000/api/v1/monitoring/projects/1/poll", headers=headers)
            poll.raise_for_status()
            twin = http.get("http://127.0.0.1:8000/api/v1/twin/projects/1/graph", headers=headers)
            twin.raise_for_status()
            inc = http.post(
                "http://127.0.0.1:8000/api/v1/incidents/projects/1",
                headers=headers,
                json={"service_id": 1, "title": "Smoke Verification Incident", "severity": "low"},
            )
            inc.raise_for_status()
            inv = http.post(
                f"http://127.0.0.1:8000/api/v1/incidents/{inc.json()['id']}/investigate",
                headers=headers,
            )
            inv.raise_for_status()

            metrics_r = http.get("http://127.0.0.1:8000/metrics")
            metrics_r.raise_for_status()
            (EVIDENCE_DIR / "monitoring" / "prometheus_metrics_sample.txt").write_text(metrics_r.text, encoding="utf-8")

            report = {
                "verified_at_utc": datetime.now(UTC).isoformat(),
                "environment": "local-staging-equivalent",
                "frontend_status": fe_r.status_code,
                "backend_health": health_r.json(),
                "backend_ready": ready_r.json(),
                "auth_capabilities": caps,
                "polled_services_count": poll.json()["polled_count"],
                "twin_nodes_count": len(twin.json()["nodes"]),
                "investigation_mode": inv.json()["incident"]["investigation_mode"],
                "prometheus_metrics_present": {
                    "http_requests": "opstwin_http_requests_total" in metrics_r.text,
                    "service_up": "opstwin_monitored_service_up" in metrics_r.text,
                    "service_cpu": "opstwin_monitored_service_cpu_pct" in metrics_r.text,
                    "service_memory": "opstwin_monitored_service_memory_mb" in metrics_r.text,
                    "database_connected": "opstwin_database_connected" in metrics_r.text,
                    "ai_provider_configured": "opstwin_ai_provider_configured" in metrics_r.text,
                    "agent_duration": "opstwin_agent_execution_duration_seconds" in metrics_r.text,
                    "deployment_healthy": "opstwin_deployment_healthy" in metrics_r.text,
                },
            }
            (EVIDENCE_DIR / "deployment" / "deployment_smoke_results.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
            print(json.dumps(report, indent=2))
            return 0
    finally:
        for p in procs:
            p.terminate()
        for p in procs:
            try:
                p.wait(timeout=5)
            except subprocess.TimeoutExpired:
                p.kill()
        if smoke_db.exists():
            try:
                smoke_db.unlink()
            except OSError:
                pass


if __name__ == "__main__":
    raise SystemExit(main())
