"""Run separate data-only admission or one comparison-only scalar audit."""

import argparse
import os
from pathlib import Path

from dcfr_high_spr_physical_transfer.native import admit_audit, audit


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("admit", "audit"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    if args.output.exists() or args.output.is_symlink():
        raise FileExistsError("retain prior high-SPR native output")
    os.environ.pop("PYTHONPATH", None)
    output = args.output.resolve()
    if args.stage == "admit":
        admit_audit(root, output)
    else:
        audit(root, output)


if __name__ == "__main__":
    main()
