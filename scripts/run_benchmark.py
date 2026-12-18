"""
Repeatable Controlled Reliability Benchmark Runner for OpsTwin AI.

Starts isolated lab microservices + OpsTwin backend on ephemeral local ports,
executes the full 7-step benchmark against live HTTP endpoints, and prints
real measured timestamps, latencies, availability, 6-agent investigation results,
and verified recovery comparison.
"""

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time

import httpx

ROOT = Path(__file__).resolve().parents[1]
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


def main() -> int:
    db_port = free_port()
    wrk_port = free_port()
    gw_port = free_port()
    api_port = free_port()

    bench_db = ROOT / "backend" / "benchmark_run.sqlite"
    if bench_db.exists():
        bench_db.unlink()

    env = os.environ.copy()
    env["LAB_DB_SERVICE_URL"] = f"http://127.0.0.1:{db_port}"
    env["LAB_WORKER_URL"] = f"http://127.0.0.1:{wrk_port}"
    env["LAB_GATEWAY_URL"] = f"http://127.0.0.1:{gw_port}"
    env["API_PORT"] = str(api_port)
    env["DATABASE_URL"] = f"sqlite:///{bench_db.as_posix()}"
    env["ENVIRONMENT"] = "test"
    env["AI_PROVIDER"] = "none"

    procs: list[subprocess.Popen] = []
    try:
        procs.append(
            subprocess.Popen(
                [PYTHON, "-m", "uvicorn", "lab_services.db_service:app", "--host", "127.0.0.1", "--port", str(db_port)],
                cwd=str(ROOT),
                env=env,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        )
        procs.append(
            subprocess.Popen(
                [PYTHON, "-m", "uvicorn", "lab_services.backend_worker:app", "--host", "127.0.0.1", "--port", str(wrk_port)],
                cwd=str(ROOT),
                env=env,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        )
        procs.append(
            subprocess.Popen(
                [PYTHON, "-m", "uvicorn", "lab_services.api_gateway:app", "--host", "127.0.0.1", "--port", str(gw_port)],
                cwd=str(ROOT),
                env=env,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        )
        procs.append(
            subprocess.Popen(
                [PYTHON, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(api_port)],
                cwd=str(ROOT / "backend"),
                env=env,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        )

        wait_healthy(f"http://127.0.0.1:{db_port}/health")
        wait_healthy(f"http://127.0.0.1:{wrk_port}/health")
        wait_healthy(f"http://127.0.0.1:{gw_port}/health")
        wait_healthy(f"http://127.0.0.1:{api_port}/ready")

        base_api = f"http://127.0.0.1:{api_port}"
        login = httpx.post(
            f"{base_api}/api/v1/auth/login",
            json={"email": "operator@opstwin.dev", "password": "OpsTwinOps!2026"},
            timeout=10.0,
        )
        login.raise_for_status()
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

        # Generate initial traffic on lab gateway so RPS & traces are real
        for _ in range(4):
            httpx.get(f"http://127.0.0.1:{gw_port}/api/orders", timeout=5.0)

        bench_resp = httpx.post(
            f"{base_api}/api/v1/evidence/projects/1/benchmark",
            headers=headers,
            timeout=60.0,
        )
        bench_resp.raise_for_status()
        result = bench_resp.json()
        result["executed_at_utc"] = datetime.now(timezone.utc).isoformat()
        print(json.dumps(result, indent=2))
        return 0
    finally:
        for p in procs:
            p.terminate()
        for p in procs:
            try:
                p.wait(timeout=5)
            except subprocess.TimeoutExpired:
                p.kill()
        if bench_db.exists():
            try:
                bench_db.unlink()
            except OSError:
                pass


if __name__ == "__main__":
    raise SystemExit(main())
