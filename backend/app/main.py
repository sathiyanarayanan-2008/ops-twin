"""OpsTwin AI FastAPI Control Plane Entrypoint."""

import logging
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

from app.api.routes import (
    analytics,
    anomalies,
    auth,
    evidence,
    health,
    incidents,
    monitoring,
    projects,
    recovery,
    simulations,
    twin,
)
from app.api.routes import (
    settings as settings_route,
)
from app.core.config import get_settings
from app.core.logging import configure_logging, request_id_ctx
from app.core.security import SlidingWindowRateLimiter, decode_access_token
from app.core.telemetry import HTTP_REQUEST_DURATION, HTTP_REQUESTS_TOTAL, setup_telemetry
from app.db.base import Base
from app.db.seed import seed_initial_data
from app.db.session import SessionLocal, engine
from app.services.ws_manager import ws_manager

configure_logging()
logger = logging.getLogger(__name__)
settings = get_settings()
rate_limiter = SlidingWindowRateLimiter(max_requests_per_minute=settings.rate_limit_per_minute)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings.validate_production_security()
    setup_telemetry()
    # Ensure schema exists in zero-dependency local dev if Alembic hasn't run yet
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_initial_data(db)
    logger.info("OpsTwin AI control plane started (env=%s)", settings.environment)
    yield
    logger.info("OpsTwin AI control plane shutting down gracefully; disposing DB pool")
    engine.dispose()


app = FastAPI(
    title="OpsTwin AI Control Plane",
    version="1.0.0",
    description="Multi-Agent Infrastructure Reliability Engineer with Digital Twin",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Request-Id"],
)


@app.middleware("http")
async def security_and_observability_middleware(request: Request, call_next):
    req_id = request.headers.get("X-Request-Id") or str(uuid.uuid4())
    token = request_id_ctx.set(req_id)
    client_host = request.client.host if request.client else "unknown"

    if request.url.path not in {"/health", "/ready", "/metrics"}:
        rate_limiter.check(client_host)

    t0 = time.perf_counter()
    try:
        response = await call_next(request)
    finally:
        request_id_ctx.reset(token)

    duration = time.perf_counter() - t0
    HTTP_REQUESTS_TOTAL.labels(
        method=request.method,
        path=request.url.path,
        status_code=str(response.status_code),
    ).inc()
    HTTP_REQUEST_DURATION.labels(method=request.method, path=request.url.path).observe(duration)

    response.headers["X-Request-Id"] = req_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Content-Security-Policy"] = "default-src 'self'; frame-ancestors 'none'"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
    return response


FastAPIInstrumentor.instrument_app(app)

app.include_router(health.router)
app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(monitoring.router)
app.include_router(twin.router)
app.include_router(anomalies.router)
app.include_router(incidents.router)
app.include_router(simulations.router)
app.include_router(recovery.router)
app.include_router(analytics.router)
app.include_router(evidence.router)
app.include_router(settings_route.router)


@app.websocket("/ws/{project_id}")
async def project_websocket(websocket: WebSocket, project_id: int, token: str = "") -> None:
    if not token:
        await websocket.close(code=4401)
        return
    try:
        decode_access_token(token)
    except Exception:
        await websocket.close(code=4401)
        return

    await ws_manager.connect(project_id, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(project_id, websocket)
