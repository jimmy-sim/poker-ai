"""One serial four-child PR128 diagnostic with an inside-cap stop."""

import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from known_turn_clipped_transfer.native import save

from known_turn_zero_row_reach_recovery.gate import (
    GAMES,
    clean_head,
    require_admission,
    source_fingerprint,
)


def run(root: Path, output: Path) -> None:
    """Keep all partials and never retry a failed or timed-out child."""
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    require_admission(root, fingerprint)
    output.mkdir(parents=True, exist_ok=False)
    start = time.perf_counter()
    save(
        output / "started.json",
        dict(
            head=head,
            source_fingerprint=fingerprint,
            parent_pid=os.getpid(),
            game_order=list(GAMES),
            internal_stop_seconds=780,
            whole_cap_seconds=900,
        ),
    )
    rows: list[dict[str, Any]] = []
    for index, game in enumerate(GAMES):
        remaining = 780 - (time.perf_counter() - start)
        if remaining <= 0:
            save(
                output / "failure.json",
                dict(
                    index=index,
                    game=game,
                    status="internal_timeout",
                    complete_children=len(rows),
                ),
            )
            raise TimeoutError("zero-row diagnostic internal stop reached")
        child_dir = output / f"path{index:02d}"
        command = [
            sys.executable,
            "scripts/study_known_turn_zero_row_reach_recovery.py",
            "child",
            "--index",
            str(index),
            "--output",
            str(child_dir),
        ]
        with (output / f"path{index:02d}.log").open("x") as stream:
            child = subprocess.Popen(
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
                    game=game,
                    pid=child.pid,
                    command=command,
                    source_head=head,
                ),
            )
            try:
                code = child.wait(timeout=remaining)
            except subprocess.TimeoutExpired:
                os.killpg(child.pid, signal.SIGTERM)
                try:
                    child.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    os.killpg(child.pid, signal.SIGKILL)
                    child.wait()
                save(
                    output / "failure.json",
                    dict(
                        index=index,
                        game=game,
                        status="internal_timeout",
                        child_pid=child.pid,
                        complete_children=len(rows),
                    ),
                )
                raise TimeoutError(
                    "zero-row diagnostic child exceeded internal stop"
                ) from None
        if code != 0 or not (child_dir / "result.json").is_file():
            save(
                output / "failure.json",
                dict(
                    index=index,
                    game=game,
                    status="child_failed",
                    child_pid=child.pid,
                    exit_code=code,
                    complete_children=len(rows),
                ),
            )
            raise ArithmeticError("one fixed zero-row child failed; no retry")
        row: dict[str, Any] = json.loads((child_dir / "result.json").read_bytes())
        if (
            row["index"] != index
            or row["game"] != game
            or row["source_fingerprint"] != fingerprint
            or row["peak_rss_bytes"] >= 1_500_000_000
        ):
            save(
                output / "failure.json",
                dict(
                    index=index,
                    game=game,
                    status="child_binding_failed",
                    complete_children=len(rows),
                ),
            )
            raise ArithmeticError("fixed child identity or RSS gate failed")
        rows.append(row)
        save(output / f"game{index:02d}.json", row)
    seconds = time.perf_counter() - start
    if seconds >= 780:
        save(
            output / "failure.json",
            dict(status="internal_timeout_after_children", seconds=seconds),
        )
        raise TimeoutError("zero-row parent internal stop reached")
    save(
        output / "result.json",
        dict(
            status="completed",
            head=head,
            source_fingerprint=fingerprint,
            rows=rows,
            seconds=seconds,
            child_count=4,
            serial=True,
            no_training=True,
            no_reference_run=True,
        ),
    )
