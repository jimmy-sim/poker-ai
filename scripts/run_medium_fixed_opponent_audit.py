"""Admit and run comparison-only issue #170 native/forward audit."""

from __future__ import annotations

import argparse
import os
import signal
from pathlib import Path

from medium_fixed_opponent_transfer.native import audit, forecast


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("admit", "audit"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists() or args.output.is_symlink():
        raise FileExistsError("retain prior native audit attempt")
    os.environ.pop("PYTHONPATH", None)
    root = Path(__file__).resolve().parents[1]
    if args.stage == "admit":
        forecast(root, args.output.resolve())
    else:
        signal.signal(
            signal.SIGALRM,
            lambda *_: (_ for _ in ()).throw(TimeoutError("fixed native cap")),
        )
        signal.setitimer(signal.ITIMER_REAL, 900)
        try:
            audit(root, args.output.resolve())
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)


if __name__ == "__main__":
    main()
