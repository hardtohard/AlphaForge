from __future__ import annotations

import subprocess
import sys
import time
import urllib.request
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PID_FILE = ROOT / "data" / "reports" / "server.pid"
OUT_FILE = ROOT / "data" / "reports" / "server.out.log"
ERR_FILE = ROOT / "data" / "reports" / "server.err.log"
URL = "http://127.0.0.1:8765/api/health"


def healthy() -> bool:
    try:
        with urllib.request.urlopen(URL, timeout=1) as response:
            return response.status == 200
    except Exception:
        return False


def main() -> None:
    if healthy():
        print("AlphaForge Local already running at http://127.0.0.1:8765")
        return

    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    creationflags = 0
    if sys.platform.startswith("win"):
        creationflags = (
            subprocess.DETACHED_PROCESS
            | subprocess.CREATE_NEW_PROCESS_GROUP
            | getattr(subprocess, "CREATE_BREAKAWAY_FROM_JOB", 0)
        )

    with OUT_FILE.open("ab") as out, ERR_FILE.open("ab") as err:
        process = subprocess.Popen(
            [sys.executable, "-u", str(ROOT / "scripts" / "run_local.py")],
            cwd=str(ROOT),
            stdout=out,
            stderr=err,
            stdin=subprocess.DEVNULL,
            creationflags=creationflags,
            close_fds=True,
        )

    PID_FILE.write_text(str(process.pid), encoding="utf-8")
    for _ in range(20):
        if healthy():
            print("AlphaForge Local running at http://127.0.0.1:8765")
            print(f"pid={process.pid}")
            return
        time.sleep(0.25)
    raise SystemExit("Server did not become healthy. Check data/reports/server.err.log")


if __name__ == "__main__":
    main()
