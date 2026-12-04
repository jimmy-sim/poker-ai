"""Thin one-shot stage entrypoint for the PR #152 read-only diagnosis."""

import argparse
from pathlib import Path

from high_spr_splice_turn_loss import admission, proof, report, trace


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("proof", "admit", "trace", "report"))
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    if args.stage == "proof":
        proof.run(root, args.output)
    elif args.stage == "admit":
        admission.run(root, args.output)
    elif args.stage == "trace":
        trace.run(root, args.output)
    else:
        report.run(root, args.output)


if __name__ == "__main__":
    main()
