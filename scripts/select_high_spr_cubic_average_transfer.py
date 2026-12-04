"""Launch the frozen score-free PR #153 physical-input selection once."""

import argparse
from pathlib import Path

from high_spr_cubic_average_transfer.selection import select


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    select(Path.cwd(), args.output)


if __name__ == "__main__":
    main()
