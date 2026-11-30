"""Run one gated final-DCFR residual-map stage."""

import argparse
from pathlib import Path

from dcfr_final_residual_map.admission import forecast
from dcfr_final_residual_map.gate import (
    clean_head,
    require_proof,
    source_fingerprint,
)
from dcfr_final_residual_map.own import run as run_own
from dcfr_final_residual_map.own import save
from dcfr_final_residual_map.proof import run as run_proof
from dcfr_final_residual_map.report import report as run_report


def main() -> None:
    """Require stage publication before real-policy tracing."""
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("proof", "admission", "own", "report"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    if args.stage == "proof":
        run_proof(root, args.output)
    elif args.stage == "admission":
        head = clean_head(root)
        fingerprint = source_fingerprint(root)
        require_proof(root, fingerprint)
        if args.output.exists():
            raise FileExistsError("retain prior admission")
        args.output.mkdir(parents=True)
        save(args.output / "decision.json", forecast(root))
        save(
            args.output / "job.json", {"head": head, "source_fingerprint": fingerprint}
        )
    elif args.stage == "own":
        run_own(root, args.output)
    else:
        run_report(root, args.output)


if __name__ == "__main__":
    main()
