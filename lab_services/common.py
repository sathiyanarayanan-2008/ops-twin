"""Shared bounded fault injection, real process telemetry, and health/metrics endpoints for lab services."""

from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
import hashlib
import os
import time
from typing import Any, Literal

from fastapi import APIRouter, HTTPException, Request, Response, status
import psutil
from pydantic import BaseModel, Field

FaultType = Literal["latency_delay", "http_503", "unavailable", "cpu_pressure"]


class InjectFaultRequest(BaseModel):
    fault_type: FaultType
    intensity: float = Field(default=1.0, ge=0.1, le=5.0)
    duration_seconds: int = Field(default=45, ge=5, le=180)


@dataclass
class FaultState:
    active: bool = False
    fault_type: FaultType | None = None
    intensity: float = 1.0
    started_at: datetime | None = None
    expires_at: datetime | None = None

    def check_expired(self) -> None:
        if self.active and self.expires_at and datetime.now(timezone.utc) >= self.expires_at:
            self.clear()

    def clear(self) -> None:
        self.active = False
        self.fault_type = None
        self.intensity = 1.0
        self.started_at = None
        self.expires_at = None

    def to_dict(self) -> dict[str, Any]:
        self.check_expired()
        return {
            "active": self.active,
            "fault_type": self.fault_type,
            "intensity": self.intensity,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
        }


@dataclass
class ServiceTelemetryState:
    service_name: str
    started_monotonic: float = field(default_factory=time.monotonic)
    fault: FaultState = field(default_factory=FaultState)
    request_timestamps: deque[float] = field(default_factory=lambda: deque(maxlen=500))
    error_flags: deque[tuple[float, bool]] = field(default_factory=lambda: deque(maxlen=200))
    latencies_ms: deque[float] = field(default_factory=lambda: deque(maxlen=200))
    recent_traces: deque[dict[str, Any]] = field(default_factory=lambda: deque(maxlen=30))
    _process: psutil.Process = field(default_factory=lambda: psutil.Process(os.getpid()))

    def __post_init__(self) -> None:
        # Prime psutil cpu_percent measurement
        self._process.cpu_percent(interval=None)

    def record_request(self, latency_ms: float, is_error: bool, trace_id: str, path: str) -> None:
        now = time.monotonic()
        self.request_timestamps.append(now)
        self.error_flags.append((now, is_error))
        self.latencies_ms.append(latency_ms)
        self.recent_traces.append(
            {
                "trace_id": trace_id,
                "path": path,
                "latency_ms": round(latency_ms, 2),
                "is_error": is_error,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        )

    def snapshot(self) -> dict[str, Any]:
        self.fault.check_expired()
        now = time.monotonic()
        window_60s = [t for t in self.request_timestamps if now - t <= 60.0]
        rps = round(len(window_60s) / 60.0, 3)

        recent_errors = [err for ts, err in self.error_flags if now - ts <= 60.0]
        error_rate_pct = (
            round((sum(1 for e in recent_errors if e) / len(recent_errors)) * 100.0, 2)
            if recent_errors
            else 0.0
        )
        avg_latency = (
            round(sum(self.latencies_ms) / len(self.latencies_ms), 2)
            if self.latencies_ms
            else None
        )
        cpu_pct = round(self._process.cpu_percent(interval=None), 2)
        mem_mb = round(self._process.memory_info().rss / (1024 * 1024), 2)
        uptime_seconds = round(now - self.started_monotonic, 1)

        is_up = not (self.fault.active and self.fault.fault_type == "unavailable")
        return {
            "service": self.service_name,
            "label": "CONTROLLED_LAB_SERVICE",
            "is_up": is_up,
            "uptime_seconds": uptime_seconds,
            "throughput_rps": rps,
            "error_rate_pct": error_rate_pct,
            "latency_avg_ms": avg_latency,
            "cpu_pct": cpu_pct,
            "memory_mb": mem_mb,
            "active_fault": self.fault.to_dict(),
            "recent_traces": list(self.recent_traces)[-10:],
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }


def apply_bounded_fault(state: ServiceTelemetryState) -> None:
    """Apply bounded fault behavior when an active lab simulation is running."""
    state.fault.check_expired()
    if not state.fault.active:
        return

    ft = state.fault.fault_type
    intensity = state.fault.intensity

    if ft == "unavailable":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"[LAB_SIMULATION] Service '{state.service_name}' marked unavailable.",
        )
    if ft == "http_503":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"[LAB_SIMULATION] Service '{state.service_name}' returning simulated HTTP 503.",
        )
    if ft == "latency_delay":
        delay_sec = min(2.5, 0.35 * intensity)
        time.sleep(delay_sec)
    elif ft == "cpu_pressure":
        # Bounded CPU burn capped strictly at 250ms per request
        work_sec = min(0.25, 0.06 * intensity)
        deadline = time.monotonic() + work_sec
        payload = b"opstwin-bounded-cpu-benchmark"
        while time.monotonic() < deadline:
            payload = hashlib.sha256(payload).digest()


def build_control_router(state: ServiceTelemetryState) -> APIRouter:
    router = APIRouter()

    @router.get("/health")
    def health(request: Request, response: Response) -> dict[str, Any]:
        t0 = time.perf_counter()
        trace_id = request.headers.get("X-Trace-Id", f"lab-{int(time.time() * 1000)}")
        try:
            apply_bounded_fault(state)
            latency_ms = (time.perf_counter() - t0) * 1000.0
            state.record_request(latency_ms, False, trace_id, "/health")
            return {
                "status": "healthy",
                "service": state.service_name,
                "label": "CONTROLLED_LAB_SERVICE",
                "uptime_seconds": round(time.monotonic() - state.started_monotonic, 1),
                "active_fault": state.fault.to_dict(),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        except HTTPException as exc:
            latency_ms = (time.perf_counter() - t0) * 1000.0
            state.record_request(latency_ms, True, trace_id, "/health")
            response.status_code = exc.status_code
            raise

    @router.get("/ready")
    def ready() -> dict[str, Any]:
        state.fault.check_expired()
        if state.fault.active and state.fault.fault_type == "unavailable":
            raise HTTPException(status_code=503, detail="Service unavailable due to active simulation")
        return {"ready": True, "service": state.service_name}

    @router.get("/metrics")
    def metrics() -> dict[str, Any]:
        return state.snapshot()

    @router.post("/_fault/inject")
    def inject_fault(req: InjectFaultRequest) -> dict[str, Any]:
        now = datetime.now(timezone.utc)
        state.fault.active = True
        state.fault.fault_type = req.fault_type
        state.fault.intensity = req.intensity
        state.fault.started_at = now
        state.fault.expires_at = now + timedelta(seconds=req.duration_seconds)
        return {
            "status": "injected",
            "service": state.service_name,
            "fault": state.fault.to_dict(),
        }

    @router.post("/_fault/clear")
    def clear_fault() -> dict[str, Any]:
        state.fault.clear()
        state.error_flags.clear()
        state.latencies_ms.clear()
        return {"status": "cleared", "service": state.service_name, "fault": state.fault.to_dict()}

    @router.post("/_fault/reset")
    def reset_service() -> dict[str, Any]:
        state.fault.clear()
        state.error_flags.clear()
        state.latencies_ms.clear()
        return {"status": "reset", "service": state.service_name, "timestamp": datetime.now(timezone.utc).isoformat()}

    return router
