"""Run the one prospectively qualified data-only PR #144 report recovery."""

import argparse
import os
from pathlib import Path

from pr144_report_recovery.gate import authenticate
from pr144_report_recovery.report import report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    if args.output.exists() or args.output.is_symlink():
        raise FileExistsError("retain earlier recovery output")
    os.environ.pop("PYTHONPATH", None)
    authenticate(root)
    report(root, args.output.resolve())


if __name__ == "__main__":
    main()
