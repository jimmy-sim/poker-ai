"""Run the fixed candidate-only OpenSpiel admission or scalar audit."""

import argparse
from pathlib import Path

from high_spr_dcfr_linear_average.native import admit_audit, audit


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("admit", "audit"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    if args.output.exists() or args.output.is_symlink():
        raise FileExistsError("retain prior gamma-one independent audit")
    if args.stage == "admit":
        admit_audit(root, args.output.resolve())
    else:
        audit(root, args.output.resolve())


if __name__ == "__main__":
    main()
