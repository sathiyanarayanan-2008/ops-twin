"""Isolated Lab Backend Worker (Port 9102) - Calls Lab DB Service."""

import os
import time
from typing import Any

from fastapi import FastAPI, HTTPException, Request
import httpx

from lab_services.common import ServiceTelemetryState, apply_bounded_fault, build_control_router

DB_SERVICE_URL = os.getenv("LAB_DB_SERVICE_URL", "http://127.0.0.1:9103")

app = FastAPI(title="OpsTwin Lab Backend Worker", version="1.0.0")
state = ServiceTelemetryState(service_name="lab-backend-worker")
app.include_router(build_control_router(state))


@app.get("/process")
async def process_workload(request: Request) -> dict[str, Any]:
    t0 = time.perf_counter()
    trace_id = request.headers.get("X-Trace-Id", f"wrk-{int(time.time() * 1000)}")
    try:
        apply_bounded_fault(state)
        async with httpx.AsyncClient(timeout=4.0, trust_env=False) as client:
            resp = await client.get(f"{DB_SERVICE_URL}/query", headers={"X-Trace-Id": trace_id})
            if resp.status_code >= 500:
                raise HTTPException(
                    status_code=503,
                    detail=f"Upstream dependency lab-db-service returned {resp.status_code}",
                )
            db_payload = resp.json()
        latency_ms = (time.perf_counter() - t0) * 1000.0
        state.record_request(latency_ms, False, trace_id, "/process")
        return {
            "service": "lab-backend-worker",
            "trace_id": trace_id,
            "db_rows": db_payload.get("row_count", 0),
            "worker_latency_ms": round(latency_ms, 2),
        }
    except httpx.RequestError as exc:
        latency_ms = (time.perf_counter() - t0) * 1000.0
        state.record_request(latency_ms, True, trace_id, "/process")
        raise HTTPException(status_code=503, detail=f"lab-db-service unreachable: {exc}") from exc
    except HTTPException:
        latency_ms = (time.perf_counter() - t0) * 1000.0
        state.record_request(latency_ms, True, trace_id, "/process")
        raise
