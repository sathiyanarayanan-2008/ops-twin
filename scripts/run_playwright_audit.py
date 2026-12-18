"""
End-to-end Playwright UI & Screenshot Runner for OpsTwin AI.

Starts isolated lab services, FastAPI backend, and Next.js production server,
then executes `npx.cmd playwright test` inside the same process tree so local ports
are reachable in Windows sandbox environments.
"""

import os
from pathlib import Path
import subprocess
import sys
import time

import httpx

ROOT = Path(__file__).resolve().parents[1]
PYTHON = str(ROOT / "backend" / ".venv" / "Scripts" / "python.exe")
if not Path(PYTHON).exists():
    PYTHON = sys.executable

EVIDENCE_DIR = ROOT / "evidence"
SCREENSHOT_DIR = EVIDENCE_DIR / "screenshots"


def wait_ok(url: str, timeout: float = 25.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            r = httpx.get(url, timeout=2.0)
            if r.status_code < 500:
                return
        except httpx.RequestError:
            pass
        time.sleep(0.25)
    raise RuntimeError(f"Timed out waiting for {url}")


def main() -> int:
    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    e2e_db = ROOT / "backend" / "playwright_e2e.sqlite"
    if e2e_db.exists():
        e2e_db.unlink()

    env = os.environ.copy()
    env["DATABASE_URL"] = f"sqlite:///{e2e_db.as_posix()}"
    env["ENVIRONMENT"] = "test"
    env["AI_PROVIDER"] = "none"
    env["RATE_LIMIT_PER_MINUTE"] = "2000"
    env["LAB_GATEWAY_URL"] = "http://127.0.0.1:9101"
    env["LAB_WORKER_URL"] = "http://127.0.0.1:9102"
    env["LAB_DB_SERVICE_URL"] = "http://127.0.0.1:9103"

    procs: list[subprocess.Popen] = []
    try:
        procs.append(
            subprocess.Popen(
                [PYTHON, "-m", "uvicorn", "lab_services.db_service:app", "--host", "127.0.0.1", "--port", "9103"],
                cwd=str(ROOT), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
        )
        procs.append(
            subprocess.Popen(
                [PYTHON, "-m", "uvicorn", "lab_services.backend_worker:app", "--host", "127.0.0.1", "--port", "9102"],
                cwd=str(ROOT), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
        )
        procs.append(
            subprocess.Popen(
                [PYTHON, "-m", "uvicorn", "lab_services.api_gateway:app", "--host", "127.0.0.1", "--port", "9101"],
                cwd=str(ROOT), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
        )
        procs.append(
            subprocess.Popen(
                [PYTHON, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"],
                cwd=str(ROOT / "backend"), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
        )
        procs.append(
            subprocess.Popen(
                ["npm.cmd", "run", "start", "--", "-H", "127.0.0.1", "-p", "3000"],
                cwd=str(ROOT / "frontend"), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
        )

        wait_ok("http://127.0.0.1:9103/health")
        wait_ok("http://127.0.0.1:9102/health")
        wait_ok("http://127.0.0.1:9101/health")
        wait_ok("http://127.0.0.1:8000/ready")
        wait_ok("http://127.0.0.1:3000/")

        res = subprocess.run(
            ["npx.cmd", "playwright", "test", "--reporter=list"],
            cwd=str(ROOT / "frontend"),
            env=env,
            capture_output=True,
            text=True,
            timeout=180,
        )
        output = (res.stdout or "") + "\n" + (res.stderr or "")
        (EVIDENCE_DIR / "tests" / "playwright_test_output.txt").write_text(output, encoding="utf-8")
        print(output)
        return res.returncode
    finally:
        for p in procs:
            p.terminate()
        for p in procs:
            try:
                p.wait(timeout=5)
            except subprocess.TimeoutExpired:
                p.kill()
        if e2e_db.exists():
            try:
                e2e_db.unlink()
            except OSError:
                pass


if __name__ == "__main__":
    raise SystemExit(main())
