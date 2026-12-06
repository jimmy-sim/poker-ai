"""Frozen public all-in switch profile, admission and own exact evaluation.

Run from the repository root with ``python -m scripts.public_allin_switch.run``.
Each scientific stage writes only new files and refuses existing outputs.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import resource
import signal
import subprocess
import time
from pathlib import Path
from typing import Any

from saved_policy_capability.spot import SPOTS

from .evaluate import load_spot, score_spot

RSS_CAP = 1_500_000_000
PROFILE_CAP = 180.0
OWN_CAP = 900.0


def peak_rss() -> int:
    """Peak resident bytes in the current process, Linux/macOS conventions."""
    value = int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    return 1024 * value if platform.system() == "Linux" else value


def guard(started: float, cap: float) -> None:
    if time.monotonic() - started >= cap:
        raise TimeoutError("frozen whole-process wall cap reached")
    if peak_rss() >= RSS_CAP:
        raise MemoryError("frozen peak RSS cap reached")


def metadata(root: Path, started: float) -> dict[str, Any]:
    return {
        "source_commit": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=root, text=True
        ).strip(),
        "dirty": bool(
            subprocess.check_output(
                ["git", "status", "--porcelain"], cwd=root, text=True
            ).strip()
        ),
        "lock_sha256": hashlib.sha256((root / "uv.lock").read_bytes()).hexdigest(),
        "python": platform.python_version(),
        "runtime_seconds": time.monotonic() - started,
        "peak_rss_bytes": peak_rss(),
    }


def write_new(path: Path, payload: dict[str, Any]) -> None:
    """Preserve partial/failed evidence; never replace a previous attempt."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x") as stream:
        json.dump(payload, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")


def profile(root: Path, output: Path, started: float) -> None:
    """Only authenticate, construct and validate rows, with no score/evaluation."""
    records: list[dict[str, Any]] = []
    for name in SPOTS:
        before = time.monotonic()
        matrix, _, _, _, selected = load_spot(root, name)
        guard(started, PROFILE_CAP)
        records.append(
            {
                "spot": name,
                "load_switch_validate_seconds": time.monotonic() - before,
                "tree_nodes": len(matrix.source.states),
                "information_rows": len(matrix.source.keys),
                "selected_rows": sum(selected),
                "peak_rss_bytes_cumulative": peak_rss(),
            }
        )
        print(json.dumps(records[-1], sort_keys=True), flush=True)
        del matrix
    write_new(
        output,
        {
            "schema": "public-allin-profile-v1",
            "spots": records,
            "metadata": metadata(root, started),
        },
    )


def admit(root: Path, profile_path: Path, output: Path, started: float) -> None:
    """Apply the published conservative forecast without any policy scoring."""
    record = json.loads(profile_path.read_bytes())
    if record["schema"] != "public-allin-profile-v1" or len(record["spots"]) != 4:
        raise ArithmeticError("complete fixed profile missing")
    if [spot["spot"] for spot in record["spots"]] != list(SPOTS):
        raise ArithmeticError("profile cohort/order changed")
    largest = max(
        float(spot["load_switch_validate_seconds"]) for spot in record["spots"]
    )
    forecast = 2 * (4 * largest + 36 * 2 + 4 * 60) + 120
    passed = (
        forecast < OWN_CAP
        and float(record["metadata"]["runtime_seconds"]) < PROFILE_CAP
        and int(record["metadata"]["peak_rss_bytes"]) < RSS_CAP
    )
    write_new(
        output,
        {
            "schema": "public-allin-admission-v1",
            "profile_sha256": hashlib.sha256(profile_path.read_bytes()).hexdigest(),
            "largest_spot_load_seconds": largest,
            "conservative_forecast_seconds": forecast,
            "own_cap_seconds": OWN_CAP,
            "rss_cap_bytes": RSS_CAP,
            "admitted": passed,
            "metadata": metadata(root, started),
        },
    )
    if not passed:
        raise ArithmeticError("frozen compute admission failed")


def own(root: Path, admission_path: Path, output: Path, started: float) -> None:
    """Run exactly one complete four-spot process after published admission."""
    admission = json.loads(admission_path.read_bytes())
    if admission["schema"] != "public-allin-admission-v1" or not admission["admitted"]:
        raise ArithmeticError("published admission is absent or failed")
    if any((output / f"{name}.json").exists() for name in SPOTS):
        raise FileExistsError(
            "own outcome already exists; no silent scientific restart"
        )
    for name in SPOTS:
        guard(started, OWN_CAP)
        matrix, d, s, hybrid, selected = load_spot(root, name)
        guard(started, OWN_CAP)
        record = score_spot(root, name, matrix, d, s, hybrid, selected)
        guard(started, OWN_CAP)
        record.update(
            {"schema": "public-allin-own-v1", "metadata": metadata(root, started)}
        )
        write_new(output / f"{name}.json", record)
        print(
            json.dumps(
                {
                    "spot": name,
                    "cells": record["cells"],
                    "exploitability_chips": record["exploitability_chips"],
                    "runtime_seconds_cumulative": record["metadata"]["runtime_seconds"],
                },
                sort_keys=True,
            ),
            flush=True,
        )
        del matrix


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("profile", "admit", "own"))
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--input", type=Path)
    args = parser.parse_args()
    # The own stage keeps job/log/exit records in its output directory before
    # launch. Reject completed per-spot results below, not that log directory.
    if args.stage != "own" and args.output.exists():
        raise FileExistsError(args.output)
    if args.stage != "profile" and args.input is None:
        parser.error("admission and own stages require --input")
    cap = PROFILE_CAP if args.stage == "profile" else OWN_CAP
    signal.signal(
        signal.SIGALRM,
        lambda *_: (_ for _ in ()).throw(TimeoutError("frozen wall alarm")),
    )
    signal.setitimer(signal.ITIMER_REAL, cap)
    started = time.monotonic()
    try:
        root = Path.cwd()
        if args.stage == "profile":
            profile(root, args.output, started)
        elif args.stage == "admit":
            assert args.input is not None
            admit(root, args.input, args.output, started)
        else:
            assert args.input is not None
            own(root, args.input, args.output, started)
        guard(started, cap)
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)


if __name__ == "__main__":
    main()
