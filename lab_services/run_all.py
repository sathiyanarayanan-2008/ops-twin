"""Convenience launcher to run all 3 isolated lab microservices concurrently."""

import subprocess
import sys
import time


def main() -> None:
    procs = [
        subprocess.Popen([sys.executable, "-m", "uvicorn", "lab_services.db_service:app", "--host", "127.0.0.1", "--port", "9103"]),
        subprocess.Popen([sys.executable, "-m", "uvicorn", "lab_services.backend_worker:app", "--host", "127.0.0.1", "--port", "9102"]),
        subprocess.Popen([sys.executable, "-m", "uvicorn", "lab_services.api_gateway:app", "--host", "127.0.0.1", "--port", "9101"]),
    ]
    print("Started OpsTwin isolated lab services on ports 9101 (gateway), 9102 (worker), 9103 (db).")
    try:
        while all(p.poll() is None for p in procs):
            time.sleep(1.0)
    except KeyboardInterrupt:
        pass
    finally:
        for p in procs:
            p.terminate()


if __name__ == "__main__":
    main()
