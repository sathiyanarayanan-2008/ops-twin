"""Isolated Lab API Gateway (Port 9101) - Calls Lab Backend Worker and Lab DB Service."""

import os
import time
from typing import Any

from fastapi import FastAPI, HTTPException, Request
import httpx

from lab_services.common import ServiceTelemetryState, apply_bounded_fault, build_control_router

WORKER_URL = os.getenv("LAB_WORKER_URL", "http://127.0.0.1:9102")
DB_SERVICE_URL = os.getenv("LAB_DB_SERVICE_URL", "http://127.0.0.1:9103")

app = FastAPI(title="OpsTwin Lab API Gateway", version="1.0.0")
state = ServiceTelemetryState(service_name="lab-api-gateway")
app.include_router(build_control_router(state))


@app.get("/api/orders")
async def get_orders(request: Request) -> dict[str, Any]:
    t0 = time.perf_counter()
    trace_id = request.headers.get("X-Trace-Id", f"gw-{int(time.time() * 1000)}")
    try:
        apply_bounded_fault(state)
        async with httpx.AsyncClient(timeout=4.5, trust_env=False) as client:
            worker_resp = await client.get(f"{WORKER_URL}/process", headers={"X-Trace-Id": trace_id})
            if worker_resp.status_code >= 500:
                raise HTTPException(
                    status_code=503,
                    detail=f"Downstream lab-backend-worker failed with {worker_resp.status_code}",
                )
            db_resp = await client.get(f"{DB_SERVICE_URL}/query", headers={"X-Trace-Id": trace_id})
            if db_resp.status_code >= 500:
                raise HTTPException(
                    status_code=503,
                    detail=f"Downstream lab-db-service failed with {db_resp.status_code}",
                )
        latency_ms = (time.perf_counter() - t0) * 1000.0
        state.record_request(latency_ms, False, trace_id, "/api/orders")
        return {
            "service": "lab-api-gateway",
            "trace_id": trace_id,
            "worker": worker_resp.json(),
            "db": db_resp.json(),
            "gateway_latency_ms": round(latency_ms, 2),
        }
    except httpx.RequestError as exc:
        latency_ms = (time.perf_counter() - t0) * 1000.0
        state.record_request(latency_ms, True, trace_id, "/api/orders")
        raise HTTPException(status_code=503, detail=f"Downstream call failed: {exc}") from exc
    except HTTPException:
        latency_ms = (time.perf_counter() - t0) * 1000.0
        state.record_request(latency_ms, True, trace_id, "/api/orders")
        raise
