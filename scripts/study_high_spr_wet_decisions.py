"""Thin single-attempt issue-176 diagnostic stage launcher."""

from __future__ import annotations

import argparse
from pathlib import Path

from high_spr_fixed_returns.worker import save_new
from high_spr_wet_decisions.gate import source_fingerprint
from high_spr_wet_decisions.stages import prerequisites, run_child, run_stage


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "stage", choices=("proof", "profile", "admission", "own", "audit", "child")
    )
    parser.add_argument("rest", nargs="*")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    if args.stage == "child":
        if len(args.rest) != 3:
            parser.error("child requires stage, index, output directory")
        stage, raw_index, raw_output = args.rest
        output = Path(raw_output)
        index = int(raw_index)
        path = output / f"path{index:02}.json"
        try:
            prerequisites(root, stage, source_fingerprint(root))
            save_new(path, run_child(root, stage, index))
        except BaseException as error:
            save_new(
                output / f"path{index:02}.failure.json",
                {
                    "type": type(error).__name__,
                    "reason": str(error),
                },
            )
            raise
    else:
        if len(args.rest) != 1:
            parser.error("stage requires one new output directory")
        run_stage(root, args.stage, Path(args.rest[0]))


if __name__ == "__main__":
    main()
