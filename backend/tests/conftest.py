"""Pytest fixtures for OpsTwin AI backend & isolated lab service integration tests."""

import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

# Configure isolated test DB before importing app modules
TEST_DB_PATH = Path(__file__).parent / "test_opstwin.sqlite"
if TEST_DB_PATH.exists():
    TEST_DB_PATH.unlink()

os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH.as_posix()}"
os.environ["ENVIRONMENT"] = "test"
os.environ["JWT_SECRET_KEY"] = "test-only-jwt-secret-key-at-least-32-chars"
os.environ["AI_PROVIDER"] = "none"
os.environ["RATE_LIMIT_PER_MINUTE"] = "1000"
os.environ["RECOVERY_COOLDOWN_SECONDS"] = "0"

from app.core.config import get_settings  # noqa: E402

get_settings.cache_clear()

from app.db.base import Base  # noqa: E402
from app.db.seed import seed_initial_data  # noqa: E402
from app.db.session import SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


@pytest.fixture(scope="session", autouse=True)
def live_lab_db_service():
    """Start a real isolated lab-db-service HTTP server for real telemetry, fault, and recovery tests."""
    port = _free_port()
    os.environ["LAB_DB_SERVICE_URL"] = f"http://127.0.0.1:{port}"
    get_settings.cache_clear()

    repo_root = Path(__file__).resolve().parents[2]
    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "lab_services.db_service:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
        ],
        cwd=str(repo_root),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    deadline = time.monotonic() + 12.0
    url = f"http://127.0.0.1:{port}/health"
    while time.monotonic() < deadline:
        try:
            r = httpx.get(url, timeout=1.0)
            if r.status_code == 200:
                break
        except httpx.RequestError:
            time.sleep(0.15)
    else:
        proc.terminate()
        raise RuntimeError("Failed to start live lab_db_service test fixture")

    yield f"http://127.0.0.1:{port}"
    proc.terminate()
    proc.wait(timeout=5)


@pytest.fixture(scope="session")
def client(live_lab_db_service):
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_initial_data(db)
        # Point lab-db-service to ephemeral test port
        from sqlalchemy import select

        from app.db.models import Service

        db_svc = db.scalar(select(Service).where(Service.slug == "lab-db-service"))
        if db_svc:
            db_svc.base_url = live_lab_db_service
            db.commit()

    with TestClient(app) as tc:
        yield tc

    if TEST_DB_PATH.exists():
        try:
            TEST_DB_PATH.unlink()
        except OSError:
            pass


def auth_headers(client: TestClient, email: str, password: str) -> dict[str, str]:
    resp = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
