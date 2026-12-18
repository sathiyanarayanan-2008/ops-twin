"""Dedicated background telemetry & simulation-cleanup worker process with graceful shutdown."""

import asyncio
import logging
import signal

from sqlalchemy import select

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.db.models import Project
from app.db.session import SessionLocal, engine
from app.services.anomaly import run_project_anomaly_sweep
from app.services.monitor import poll_project_services
from app.services.simulator import cleanup_expired_simulations

configure_logging()
logger = logging.getLogger("opstwin.worker")


async def run_worker_cycle() -> None:
    with SessionLocal() as db:
        cleaned = await cleanup_expired_simulations(db)
        if cleaned:
            logger.info("Auto-cleaned %d expired simulation(s)", cleaned)
        projects = list(db.scalars(select(Project)))
        for project in projects:
            await poll_project_services(db, project.id, source="worker_poll")
            await run_project_anomaly_sweep(db, project.id)


async def main() -> None:
    settings = get_settings()
    interval = max(3, settings.monitor_poll_interval_seconds)
    stop_event = asyncio.Event()

    def _handle_stop(*_args) -> None:
        logger.info("Shutdown signal received; draining worker cycle...")
        stop_event.set()

    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            signal.signal(sig, _handle_stop)
        except (ValueError, OSError):
            pass

    logger.info("OpsTwin background worker started (poll_interval=%ss)", interval)
    try:
        while not stop_event.is_set():
            try:
                await run_worker_cycle()
            except Exception as exc:
                logger.exception("Worker cycle failed: %s", exc)
            try:
                await asyncio.wait_for(stop_event.wait(), timeout=interval)
            except TimeoutError:
                pass
    finally:
        engine.dispose()
        logger.info("OpsTwin background worker exited cleanly")


if __name__ == "__main__":
    asyncio.run(main())
