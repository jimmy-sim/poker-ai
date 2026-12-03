"""Build the fixed sixteen-case and thirty-five-row gamma-one report."""

import argparse
from pathlib import Path

from high_spr_dcfr_linear_average.report import report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    if args.output.exists() or args.output.is_symlink():
        raise FileExistsError("retain prior gamma-one report")
    report(root, args.output.resolve())


if __name__ == "__main__":
    main()
