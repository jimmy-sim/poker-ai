"""Thin CLI for the prospectively fixed PR128 read-only diagnosis."""

import argparse
from pathlib import Path

from known_turn_clipped_transfer.native import save
from known_turn_zero_row_reach_recovery import child, process, proof, report
from known_turn_zero_row_reach_recovery.forecast import admission, profile
from known_turn_zero_row_reach_recovery.gate import (
    clean_head,
    require_profile,
    require_proof,
    source_fingerprint,
)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "stage",
        choices=("proof", "profile", "admit", "own", "child", "report"),
    )
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--index", type=int)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    if args.stage == "child":
        if args.index is None:
            parser.error("child requires --index")
        child.run(root, args.index, args.output)
    elif args.index is not None:
        parser.error("--index only applies to child")
    elif args.stage == "proof":
        proof.run(root, args.output)
    elif args.stage == "profile":
        clean_head(root)
        fingerprint = source_fingerprint(root)
        require_proof(root, fingerprint)
        result = profile(root)
        args.output.mkdir(parents=True, exist_ok=False)
        save(args.output / "result.json", result)
    elif args.stage == "admit":
        clean_head(root)
        fingerprint = source_fingerprint(root)
        require_profile(root, fingerprint)
        result = admission(root)
        args.output.mkdir(parents=True, exist_ok=False)
        save(args.output / "decision.json", result)
    elif args.stage == "own":
        process.run(root, args.output)
    elif args.stage == "report":
        report.run(root, args.output)


if __name__ == "__main__":
    main()
