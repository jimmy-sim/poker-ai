"""Thin stage launcher for prospectively fixed PR151 saved-policy study."""

import argparse
from pathlib import Path

from high_spr_street_splice.admission import run as admit
from high_spr_street_splice.native import audit
from high_spr_street_splice.own import run as own
from high_spr_street_splice.proof import run as proof
from high_spr_street_splice.report import report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "stage",
        choices=("proof", "admit-own", "own", "admit-audit", "audit", "report"),
    )
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    if args.stage == "proof":
        proof(root, args.output)
    elif args.stage == "admit-own":
        admit(root, args.output, "own")
    elif args.stage == "own":
        own(root, args.output)
    elif args.stage == "admit-audit":
        admit(root, args.output, "audit")
    elif args.stage == "audit":
        audit(root, args.output)
    else:
        report(root, args.output)


if __name__ == "__main__":
    main()
