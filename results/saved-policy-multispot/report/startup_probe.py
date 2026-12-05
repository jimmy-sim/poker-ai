"""Measure one first-process time to the prompt for each fixed saved spot.

Run from the repository root with the chosen project interpreter and a new
ignored output path. This is a local usability probe, not a poker-strength test.
"""

from __future__ import annotations

import argparse
import json
import os
import select
import subprocess
import sys
import time
from collections.abc import Sequence
from pathlib import Path

SPOTS = ("dry-a", "wet-a", "dry-b", "wet-b")
PROMPT = b"Your action > "
DEADLINE_SECONDS = 120.0


def time_to_prompt(root: Path, spot: str) -> dict[str, object]:
    """Launch one verified policy process and stop at its first user prompt."""
    command = [
        sys.executable,
        "-u",
        "scripts/play_heads_up.py",
        "--mode",
        "saved-spot",
        "--spot",
        spot,
        "--seed",
        "7",
    ]
    started = time.monotonic()
    process = subprocess.Popen(
        command,
        cwd=root,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        bufsize=0,
    )
    transcript = bytearray()
    try:
        assert process.stdout is not None
        assert process.stdin is not None
        deadline = started + DEADLINE_SECONDS
        while PROMPT not in transcript:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError(f"{spot}: first prompt deadline reached")
            ready, _, _ = select.select([process.stdout], [], [], remaining)
            if not ready:
                raise TimeoutError(f"{spot}: first prompt deadline reached")
            chunk = os.read(process.stdout.fileno(), 65536)
            if not chunk:
                raise RuntimeError(
                    f"{spot}: exited before prompt: {transcript[-500:]!r}"
                )
            transcript.extend(chunk)
        seconds = time.monotonic() - started
        if (
            b"Bot cards: [hidden]" not in transcript
            or b"Supported actions:" not in transcript
        ):
            raise RuntimeError(
                f"{spot}: expected private-card and action display absent"
            )
        process.stdin.write(b"quit\n")
        process.stdin.flush()
        process.wait(timeout=10)
        if process.returncode != 0:
            raise RuntimeError(f"{spot}: quit returned {process.returncode}")
        return {
            "spot": spot,
            "seconds_to_first_prompt": seconds,
            "command": command,
            "status": "passed",
        }
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    root = Path(__file__).resolve().parents[3]
    if args.output.exists():
        raise FileExistsError(args.output)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, object]] = []
    for spot in SPOTS:
        row = time_to_prompt(root, spot)
        rows.append(row)
        args.output.write_text(json.dumps(rows, indent=2) + "\n")
        seconds = row["seconds_to_first_prompt"]
        assert isinstance(seconds, float)
        print(spot, round(seconds, 3), "s")


if __name__ == "__main__":
    main()
