"""Thin one-stage launcher for issue #178's data-only recovery."""

from __future__ import annotations

import argparse
from pathlib import Path

from high_spr_wet_row_recovery.stages import STAGES, run_stage


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=STAGES)
    parser.add_argument("output")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    run_stage(root, args.stage, Path(args.output))


if __name__ == "__main__":
    main()
