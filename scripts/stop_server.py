from __future__ import annotations

import os
import signal
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PID_FILE = ROOT / "data" / "reports" / "server.pid"


def main() -> None:
    if not PID_FILE.exists():
        print("No server pid file found.")
        return
    pid = int(PID_FILE.read_text(encoding="utf-8").strip())
    try:
        os.kill(pid, signal.SIGTERM)
        print(f"Stopped AlphaForge Local pid={pid}")
    except ProcessLookupError:
        print(f"Process pid={pid} is not running.")
    finally:
        PID_FILE.unlink(missing_ok=True)


if __name__ == "__main__":
    main()

