"""Run one ordered stage of the prospectively fixed late-window readout."""

import argparse
from pathlib import Path

from known_turn_clipped_transfer.native import save
from known_turn_late_window.forecast import audit_forecast, own_forecast
from known_turn_late_window.gate import (
    clean_head,
    require_own,
    require_source,
    source_fingerprint,
)
from known_turn_late_window.native import audit
from known_turn_late_window.own import run
from known_turn_late_window.proof import fictional_proof
from known_turn_late_window.report import report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "stage", choices=("proof", "admit", "own", "audit-admit", "audit", "report")
    )
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = Path.cwd()
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    if args.stage == "proof":
        require_source(root, fingerprint)
        args.output.mkdir(parents=True, exist_ok=False)
        save(
            args.output / "result.json",
            dict(fictional_proof(), head=head, source_fingerprint=fingerprint),
        )
    elif args.stage == "admit":
        from known_turn_late_window.gate import require_proof

        require_proof(root, fingerprint)
        args.output.mkdir(parents=True, exist_ok=False)
        save(args.output / "decision.json", own_forecast(root))
    elif args.stage == "own":
        run(root, args.output)
    elif args.stage == "audit-admit":
        require_own(root, fingerprint)
        args.output.mkdir(parents=True, exist_ok=False)
        save(args.output / "decision.json", audit_forecast(root))
    elif args.stage == "audit":
        audit(root, args.output)
    else:
        report(root, args.output)


if __name__ == "__main__":
    main()
