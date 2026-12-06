from __future__ import annotations

import json
import os
import resource
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

command = [
    "/private/tmp/poker-medium-fixed-opponent-env/bin/python",
    "scripts/study_medium_fixed_opponent_transfer.py",
    "proof",
    "--output",
    "results/medium-fixed-opponent-transfer/proof",
]
log_path = Path("/private/tmp/pr171-proof-metered.log")
receipt_path = Path("/private/tmp/pr171-proof-metered.json")
started = datetime.now(UTC).isoformat()
tick = time.monotonic()
status = "completed"
with log_path.open("x") as log:
    child = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT)
    try:
        code = child.wait(timeout=180)
    except subprocess.TimeoutExpired:
        status = "timeout"
        child.kill()
        code = child.wait()
usage = resource.getrusage(resource.RUSAGE_CHILDREN)
rss = usage.ru_maxrss if sys.platform == "darwin" else usage.ru_maxrss * 1024
record = {
    "status": status,
    "command": command,
    "head": "7fc80750",
    "child_pid": child.pid,
    "started_utc": started,
    "finished_utc": datetime.now(UTC).isoformat(),
    "elapsed_seconds": time.monotonic() - tick,
    "watchdog_seconds": 180,
    "peak_rss_bytes": rss,
    "rss_cap_bytes_strict": 1500000000,
    "exit_code": code,
    "log": str(log_path),
}
with receipt_path.open("x") as stream:
    json.dump(record, stream, sort_keys=True, indent=2)
    stream.write("\n")
    stream.flush()
    os.fsync(stream.fileno())
print(json.dumps(record, sort_keys=True))
if status != "completed" or code != 0 or rss >= 1500000000:
    sys.exit(1)
