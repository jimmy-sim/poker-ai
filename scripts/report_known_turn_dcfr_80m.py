"""Build the fixed 80m report from published own and reference evidence."""

import argparse
import os
from pathlib import Path

from known_turn_dcfr_80m.report import report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    if args.output.exists() or args.output.is_symlink():
        raise FileExistsError("retain prior fixed 80m report")
    os.environ.pop("PYTHONPATH", None)
    report(root, args.output.resolve())


if __name__ == "__main__":
    main()
