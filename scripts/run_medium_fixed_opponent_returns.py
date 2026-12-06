"""Profile, admit and evaluate exact fixed-opponent issue #170 returns."""

from __future__ import annotations

import argparse
import os
import signal
from pathlib import Path

from medium_fixed_opponent_transfer.returns import admit, evaluate, load_profile


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("profile", "admit", "evaluate"))
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists() or args.output.is_symlink():
        raise FileExistsError("retain prior exact-return attempt")
    os.environ.pop("PYTHONPATH", None)
    root = Path(__file__).resolve().parents[1]
    if args.stage == "admit":
        admit(root, args.output.resolve())
        return
    cap = 120 if args.stage == "profile" else 900
    signal.signal(
        signal.SIGALRM,
        lambda *_: (_ for _ in ()).throw(TimeoutError("fixed exact-return wall cap")),
    )
    signal.setitimer(signal.ITIMER_REAL, cap)
    try:
        if args.stage == "profile":
            load_profile(root, args.output.resolve())
        else:
            evaluate(root, args.output.resolve())
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)


if __name__ == "__main__":
    main()
