"""Isolated Lab DB Service (Port 9103) - SQLite-backed demonstration data store."""

from datetime import datetime, timezone
import os
import sqlite3
import time
from typing import Any

from fastapi import FastAPI, HTTPException, Request

from lab_services.common import ServiceTelemetryState, apply_bounded_fault, build_control_router

app = FastAPI(title="OpsTwin Lab DB Service", version="1.0.0")
state = ServiceTelemetryState(service_name="lab-db-service")
app.include_router(build_control_router(state))

DB_PATH = os.getenv("LAB_DB_PATH", ":memory:")
_conn = sqlite3.connect(DB_PATH, check_same_thread=False)
_conn.execute(
    "CREATE TABLE IF NOT EXISTS demo_orders (id INTEGER PRIMARY KEY AUTOINCREMENT, item TEXT, amount REAL, created_at TEXT)"
)
if _conn.execute("SELECT COUNT(*) FROM demo_orders").fetchone()[0] == 0:
    _conn.executemany(
        "INSERT INTO demo_orders (item, amount, created_at) VALUES (?, ?, ?)",
        [
            ("compute-node-small", 42.5, datetime.now(timezone.utc).isoformat()),
            ("postgres-cluster-lab", 88.0, datetime.now(timezone.utc).isoformat()),
            ("telemetry-collector", 19.25, datetime.now(timezone.utc).isoformat()),
        ],
    )
    _conn.commit()


@app.get("/query")
def query_orders(request: Request) -> dict[str, Any]:
    t0 = time.perf_counter()
    trace_id = request.headers.get("X-Trace-Id", f"db-{int(time.time() * 1000)}")
    try:
        apply_bounded_fault(state)
        rows = _conn.execute("SELECT id, item, amount, created_at FROM demo_orders ORDER BY id DESC LIMIT 10").fetchall()
        latency_ms = (time.perf_counter() - t0) * 1000.0
        state.record_request(latency_ms, False, trace_id, "/query")
        return {
            "service": "lab-db-service",
            "trace_id": trace_id,
            "row_count": len(rows),
            "rows": [{"id": r[0], "item": r[1], "amount": r[2], "created_at": r[3]} for r in rows],
            "latency_ms": round(latency_ms, 2),
        }
    except HTTPException:
        latency_ms = (time.perf_counter() - t0) * 1000.0
        state.record_request(latency_ms, True, trace_id, "/query")
        raise
