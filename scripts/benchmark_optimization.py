"""
Measures actual performance before and after optimization:
1. poll_project_services() latency across 4 services (n=10 runs)
2. monitoring_overview + digital twin graph latency (n=10 runs)
3. 6-agent investigation prompt payload bytes/estimated tokens (per 6-agent run)
"""

import asyncio
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time

import httpx

ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "backend"
sys.path.insert(0, str(BACKEND_DIR))

PYTHON = str(BACKEND_DIR / ".venv" / "Scripts" / "python.exe")
if not Path(PYTHON).exists():
    PYTHON = sys.executable


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def wait_ok(url: str, timeout: float = 15.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            r = httpx.get(url, timeout=1.5, trust_env=False)
            if r.status_code == 200:
                return
        except httpx.RequestError:
            pass
        time.sleep(0.15)
    raise RuntimeError(f"Timed out waiting for {url}")


async def measure(phase_label: str) -> dict:
    db_port, wrk_port, gw_port = free_port(), free_port(), free_port()
    bench_db = BACKEND_DIR / f"opt_bench_{phase_label}.sqlite"
    if bench_db.exists():
        bench_db.unlink()

    os.environ["LAB_DB_SERVICE_URL"] = f"http://127.0.0.1:{db_port}"
    os.environ["LAB_WORKER_URL"] = f"http://127.0.0.1:{wrk_port}"
    os.environ["LAB_GATEWAY_URL"] = f"http://127.0.0.1:{gw_port}"
    os.environ["DATABASE_URL"] = f"sqlite:///{bench_db.as_posix()}"
    os.environ["ENVIRONMENT"] = "test"
    os.environ["AI_PROVIDER"] = "none"

    from app.core.config import get_settings

    get_settings.cache_clear()

    from app.db.base import Base
    from app.db.models import Incident, Project, Service
    from app.db.seed import seed_initial_data
    from app.db.session import SessionLocal, engine
    from app.services.agents import AGENT_DEFINITIONS, _gather_incident_context
    from app.services.monitor import poll_project_services
    from app.services.twin import build_digital_twin_graph

    env = os.environ.copy()
    procs = [
        subprocess.Popen([PYTHON, "-m", "uvicorn", "lab_services.db_service:app", "--host", "127.0.0.1", "--port", str(db_port)], cwd=str(ROOT), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL),
        subprocess.Popen([PYTHON, "-m", "uvicorn", "lab_services.backend_worker:app", "--host", "127.0.0.1", "--port", str(wrk_port)], cwd=str(ROOT), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL),
        subprocess.Popen([PYTHON, "-m", "uvicorn", "lab_services.api_gateway:app", "--host", "127.0.0.1", "--port", str(gw_port)], cwd=str(ROOT), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL),
    ]

    try:
        wait_ok(f"http://127.0.0.1:{db_port}/health")
        wait_ok(f"http://127.0.0.1:{wrk_port}/health")
        wait_ok(f"http://127.0.0.1:{gw_port}/health")

        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        with SessionLocal() as db:
            seed_initial_data(db)
            from sqlalchemy import select

            # Point control API node to db_port so all 4 nodes are reachable during poll
            ctrl = db.scalar(select(Service).where(Service.slug == "opstwin-control-api"))
            if ctrl:
                ctrl.base_url = f"http://127.0.0.1:{db_port}"
                db.commit()

            # 1. Poll latency across n=10 runs
            poll_times_ms: list[float] = []
            for _ in range(10):
                t0 = time.perf_counter()
                await poll_project_services(db, 1, source="opt_bench")
                poll_times_ms.append(round((time.perf_counter() - t0) * 1000.0, 2))

            # 2. Digital Twin graph build latency across n=20 runs
            twin_times_ms: list[float] = []
            for _ in range(20):
                t0 = time.perf_counter()
                build_digital_twin_graph(db, 1)
                twin_times_ms.append(round((time.perf_counter() - t0) * 1000.0, 2))

            # 3. 6-Agent context payload size
            svc = db.scalar(select(Service).where(Service.slug == "lab-api-gateway"))
            assert svc is not None
            inc = Incident(project_id=1, service_id=svc.id, title="Opt Bench", severity="high", status="open")
            db.add(inc)
            db.commit()
            db.refresh(inc)
            ctx = _gather_incident_context(db, inc)

            # Check if role-sliced helper exists (post-optimization)
            try:
                from app.services.agents import _build_agent_context_slice  # type: ignore

                total_prompt_bytes = sum(
                    len(json.dumps(_build_agent_context_slice(name, ctx), default=str))
                    for name, _ in AGENT_DEFINITIONS
                )
            except ImportError:
                single_len = len(json.dumps(ctx, default=str))
                total_prompt_bytes = single_len * len(AGENT_DEFINITIONS)

            return {
                "phase": phase_label,
                "poll_iterations": len(poll_times_ms),
                "poll_avg_ms": round(sum(poll_times_ms) / len(poll_times_ms), 2),
                "poll_min_ms": min(poll_times_ms),
                "poll_max_ms": max(poll_times_ms),
                "twin_iterations": len(twin_times_ms),
                "twin_avg_ms": round(sum(twin_times_ms) / len(twin_times_ms), 2),
                "agent_pipeline_context_bytes": total_prompt_bytes,
                "agent_pipeline_estimated_tokens": round(total_prompt_bytes / 4.0),
            }
    finally:
        for p in procs:
            p.terminate()
        for p in procs:
            try:
                p.wait(timeout=5)
            except subprocess.TimeoutExpired:
                p.kill()
        engine.dispose()
        if bench_db.exists():
            try:
                bench_db.unlink()
            except OSError:
                pass


if __name__ == "__main__":
    label = sys.argv[1] if len(sys.argv) > 1 else "before"
    result = asyncio.run(measure(label))
    out_dir = ROOT / "evidence"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"opt_{label}.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
