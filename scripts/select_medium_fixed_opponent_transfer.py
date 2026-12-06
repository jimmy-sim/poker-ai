"""Run one issue #170 score-free selection or freeze its saved raw inputs."""

from __future__ import annotations

import argparse
import os
import signal
from pathlib import Path

from medium_fixed_opponent_transfer.selection import freeze, select


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("select", "freeze"))
    parser.add_argument("--output", type=Path)
    parser.add_argument("--input", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    os.environ.pop("PYTHONPATH", None)
    if args.stage == "select":
        if args.output is None or args.input is not None:
            parser.error("select requires only --output")
        if args.output.exists() or args.output.is_symlink():
            raise FileExistsError("retain prior one-time selection")
        signal.signal(
            signal.SIGALRM,
            lambda *_: (_ for _ in ()).throw(TimeoutError("fixed selection wall cap")),
        )
        signal.setitimer(signal.ITIMER_REAL, 900)
        try:
            select(root, args.output.resolve())
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
    else:
        if args.input is None or args.output is not None:
            parser.error("freeze requires only --input")
        freeze(root, args.input.resolve())


if __name__ == "__main__":
    main()
