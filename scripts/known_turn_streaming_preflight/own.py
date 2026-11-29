"""One capped parent runs exactly four fixed policy-only children serially."""

import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from known_turn_clipped_transfer.native import save

from known_turn_streaming_preflight.gate import (
    clean_head,
    require_admission,
    source_fingerprint,
)
from known_turn_streaming_preflight.plan import contract

MAX_RSS = 1_500_000_000
INTERNAL_SECONDS = 780


def child_command(root: Path, index: int, output: Path) -> list[str]:
    """Use the exact locked parent interpreter in a new child session."""
    if index not in range(4) or not output.is_relative_to(root):
        raise ValueError("unregistered serial child command")
    return [
        sys.executable,
        "scripts/study_known_turn_streaming_preflight.py",
        "child",
        "--index",
        str(index),
        "--output",
        str(output),
    ]


def run(root: Path, output: Path) -> None:
    """Never overlap children, retry a failure or overwrite partial bytes."""
    data = contract(root)
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    require_admission(root, fingerprint)
    started = time.perf_counter()
    output.mkdir(parents=True, exist_ok=False)
    save(
        output / "started.json",
        dict(status="started", head=head, source_fingerprint=fingerprint, cases=4),
    )
    rows: list[dict[str, Any]] = []
    active: subprocess.Popen[bytes] | None = None
    try:
        for index, item in enumerate(data["inputs"]):
            if time.perf_counter() - started >= INTERNAL_SECONDS:
                raise TimeoutError("serial preflight internal 780-second stop")
            child_output = output / f"path{index:02d}"
            command = child_command(root, index, child_output)
            log = output / f"path{index:02d}.log"
            with log.open("x") as stream:
                active = subprocess.Popen(
                    command,
                    cwd=root,
                    stdout=stream,
                    stderr=subprocess.STDOUT,
                    start_new_session=True,
                )
                save(
                    output / f"path{index:02d}-started.json",
                    dict(
                        index=index,
                        game=item["game"],
                        child_pid=active.pid,
                        command=command,
                    ),
                )
                remaining = INTERNAL_SECONDS - (time.perf_counter() - started)
                if remaining <= 0:
                    raise TimeoutError("serial preflight internal 780-second stop")
                try:
                    code = active.wait(timeout=remaining)
                except subprocess.TimeoutExpired as error:
                    raise TimeoutError(
                        "serial child exceeded internal 780-second stop"
                    ) from error
            active = None
            if code != 0:
                raise RuntimeError(f"fixed serial child {index} exited {code}")
            row: dict[str, Any] = json.loads(
                (child_output / "result.json").read_bytes()
            )
            if (
                row["status"] != "completed_unscored"
                or row["index"] != index
                or row["game"] != item["game"]
                or row["source_fingerprint"] != fingerprint
                or row["candidate_score_calls"] != 0
                or row["comparison_reference_calls"] != 0
                or row["recall_violations"] != 0
                or not 0 < row["peak_rss_bytes"] < MAX_RSS
            ):
                raise ArithmeticError("fixed serial resource case gate failed")
            save(output / f"game{index:02d}.json", row)
            rows.append(row)
        elapsed = time.perf_counter() - started
        if elapsed >= INTERNAL_SECONDS or len(rows) != 4:
            raise TimeoutError("incomplete serial resource grid within internal cap")
        save(
            output / "result.json",
            dict(
                status="completed_unscored",
                head=head,
                source_fingerprint=fingerprint,
                rows=rows,
                whole_seconds=elapsed,
                maximum_child_peak_rss_bytes=max(row["peak_rss_bytes"] for row in rows),
                no_training=True,
                no_candidate_strength_score=True,
                no_reference=True,
                serial_children=True,
            ),
        )
    except BaseException as error:
        if active is not None and active.poll() is None:
            os.killpg(active.pid, signal.SIGTERM)
            try:
                active.wait(timeout=10)
            except subprocess.TimeoutExpired:
                os.killpg(active.pid, signal.SIGKILL)
                active.wait()
        save(
            output / "failure.json",
            dict(
                status="failed_retained",
                head=head,
                source_fingerprint=fingerprint,
                completed_games=len(rows),
                error=dict(type=type(error).__name__, reason=str(error)),
                whole_seconds=time.perf_counter() - started,
            ),
        )
        raise
