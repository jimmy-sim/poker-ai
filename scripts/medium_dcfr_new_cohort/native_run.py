"""Source-bound, capped parent for the fixed issue #186 profile/audit."""

from __future__ import annotations

import argparse
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
if sys.path[0] == str(Path(__file__).resolve().parent):
    sys.path.pop(0)  # Avoid shadowing stdlib `profile` during direct execution.
sys.path.insert(0, str(ROOT / "scripts"))

from river_generalization.gate import require_archive  # noqa: E402

from medium_dcfr_new_cohort.gate import (  # noqa: E402
    RETURNS,
    clean_head,
    require_native_admission,
    require_own,
    source_fingerprint,
)
from medium_dcfr_new_cohort.native_audit import peak_rss_bytes, write_once  # noqa: E402
from medium_dcfr_new_cohort.native_summary import assemble  # noqa: E402
from medium_dcfr_new_cohort.plan import GAMES, MAX_RSS  # noqa: E402

PROFILE_CAP_SECONDS = 180
AUDIT_WORK_SECONDS = 780

CLI = ROOT / "scripts/medium_dcfr_new_cohort/native_cli.py"


def child(
    stage: str,
    index: int | None,
    output: Path,
    log_dir: Path,
    *,
    timeout_seconds: float,
) -> dict[str, Any]:
    """Run one new process with strict RSS/time watchdog and retained output."""
    if timeout_seconds <= 0:
        raise TimeoutError("stage has no time budget")
    name = stage if index is None else f"{stage}-{index:02d}"
    command = [sys.executable, str(CLI), stage, "--output", str(output)]
    source_head = clean_head(ROOT)
    if index is not None:
        command.extend(("--index", str(index)))
    started = time.monotonic()
    with (log_dir / f"{name}.log").open("x") as stream:
        process = subprocess.Popen(
            command,
            cwd=ROOT,
            stdout=stream,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        record: dict[str, Any] = {
            "stage": stage,
            "index": index,
            "owner": "active Codex session",
            "source_head": source_head,
            "command": command,
            "pid": process.pid,
            "timeout_seconds": timeout_seconds,
            "log": str(log_dir / f"{name}.log"),
            "output": str(output),
            "status": "running",
        }
        write_once(log_dir / f"{name}-launch.json", record)
        peak = 0
        try:
            while process.poll() is None:
                if time.monotonic() - started >= timeout_seconds:
                    raise TimeoutError("child wall cap reached")
                observed = subprocess.run(
                    ["ps", "-o", "rss=", "-p", str(process.pid)],
                    check=False,
                    capture_output=True,
                    text=True,
                )
                if observed.returncode == 0 and observed.stdout.strip():
                    peak = max(peak, int(observed.stdout.strip()) * 1024)
                    if peak >= MAX_RSS:
                        raise MemoryError("child strict RSS cap reached")
                time.sleep(0.1)
        except BaseException:
            os.killpg(process.pid, signal.SIGTERM)
            process.wait()
            raise
        finally:
            record.update(
                status="finished" if process.poll() == 0 else "failed_retained",
                returncode=process.poll(),
                wall_seconds=time.monotonic() - started,
                sampled_peak_rss_bytes=peak,
            )
            write_once(log_dir / f"{name}-finished.json", record)
    if process.returncode:
        raise ArithmeticError(f"{name} child failed; retained log and output")
    if peak >= MAX_RSS or record["wall_seconds"] >= timeout_seconds:
        raise ArithmeticError(f"{name} cap reached")
    return record


def run_profile(output: Path, log_dir: Path) -> None:
    """Eight score-blind arm loads, each in its own child, whole cap 180s."""
    clean_head(ROOT)
    fingerprint = source_fingerprint(ROOT)
    require_own(ROOT, fingerprint)
    require_archive(ROOT, ROOT / RETURNS, "returns_published", fingerprint)
    output.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    rows: list[dict[str, Any]] = []
    try:
        for arm in range(8):
            remaining = PROFILE_CAP_SECONDS - (time.monotonic() - started)
            child(
                "profile-arm",
                arm,
                output / f"arm{arm:02d}",
                log_dir,
                timeout_seconds=remaining,
            )
            row: dict[str, Any] = json.loads(
                (output / f"arm{arm:02d}" / "result.json").read_bytes()
            )
            if (
                row.get("index") != arm
                or row.get("game") != GAMES[arm // 2]
                or not row.get("no_score_or_reference")
            ):
                raise ArithmeticError("score-blind profile row changed")
            rows.append(row)
        seconds = time.monotonic() - started
        rss = peak_rss_bytes()
        if seconds >= PROFILE_CAP_SECONDS or rss >= MAX_RSS:
            raise ArithmeticError("whole profile cap reached")
        write_once(
            output / "result.json",
            {
                "status": "completed",
                "source_fingerprint": fingerprint,
                "no_score_or_reference": True,
                "whole_seconds": seconds,
                "parent_peak_rss_bytes": rss,
                "rows": rows,
            },
        )
    except BaseException as error:
        write_once(
            output / "failure.json",
            {
                "status": "failed_retained",
                "complete_arm_count": len(rows),
                "seconds": time.monotonic() - started,
                "failure": {"type": type(error).__name__, "reason": str(error)},
            },
        )
        raise


def run_audit(output: Path, log_dir: Path) -> None:
    """One admitted 900s audit; stop work by 780s and retain each arm."""
    clean_head(ROOT)
    fingerprint = source_fingerprint(ROOT)
    require_native_admission(ROOT, fingerprint)
    output.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    completed = 0
    try:
        for index in range(8):
            remaining = AUDIT_WORK_SECONDS - (time.monotonic() - started)
            if remaining <= 0:
                raise TimeoutError("audit work deadline reached before next arm")
            child(
                "audit-arm",
                index,
                output / f"arm{index:02d}",
                log_dir,
                timeout_seconds=min(90, remaining),
            )
            completed += 1
            if peak_rss_bytes() >= MAX_RSS:
                raise MemoryError("audit parent strict RSS cap reached")
        assemble(
            ROOT,
            output,
            wall_seconds=time.monotonic() - started,
            peak_rss=peak_rss_bytes(),
        )
    except BaseException as error:
        if not (output / "failure.json").exists():
            write_once(
                output / "failure.json",
                {
                    "status": "failed_retained",
                    "source_fingerprint": fingerprint,
                    "complete_arm_count": completed,
                    "seconds": time.monotonic() - started,
                    "failure": {"type": type(error).__name__, "reason": str(error)},
                },
            )
        raise


def main() -> None:
    """Invoke one frozen parent stage with a durable non-temporary log path."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("profile", "audit"))
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--log-dir", required=True, type=Path)
    args = parser.parse_args()
    log_dir: Path = args.log_dir
    if not log_dir.is_absolute() or str(log_dir).startswith("/private/tmp"):
        parser.error("logs must use an absolute durable non-temporary path")
    log_dir.mkdir(parents=True, exist_ok=False)
    signal.signal(
        signal.SIGALRM,
        lambda *_: (_ for _ in ()).throw(TimeoutError("whole native stage cap")),
    )
    if args.stage == "profile":
        signal.setitimer(signal.ITIMER_REAL, 180)
        try:
            run_profile(args.output, log_dir)
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
    else:
        signal.setitimer(signal.ITIMER_REAL, 900)
        try:
            run_audit(args.output, log_dir)
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)


if __name__ == "__main__":
    main()
