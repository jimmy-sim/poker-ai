"""Draw the one frozen, score-free high-SPR physical-input cohort."""

import argparse
import os
from pathlib import Path

from dcfr_high_spr_physical_transfer.selection import select


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    if args.output.exists() or args.output.is_symlink():
        raise FileExistsError("retain prior high-SPR physical selection")
    os.environ.pop("PYTHONPATH", None)
    select(root, args.output.resolve())


if __name__ == "__main__":
    main()
