"""One stage of the preregistered zero-late-mass fallback comparison."""

import argparse
from pathlib import Path

from known_turn_clipped_transfer.native import save
from known_turn_zero_mass_anchor.child import run as run_child
from known_turn_zero_mass_anchor.forecast import (
    audit_forecast,
    own_forecast,
    prior_profile,
)
from known_turn_zero_mass_anchor.gate import (
    clean_head,
    require_own,
    require_profile,
    require_proof,
    require_source,
    source_fingerprint,
)
from known_turn_zero_mass_anchor.native import audit, worker
from known_turn_zero_mass_anchor.own import run as run_own
from known_turn_zero_mass_anchor.proof import fictional_proof
from known_turn_zero_mass_anchor.report import report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "stage",
        choices=(
            "proof",
            "profile",
            "admit",
            "own",
            "child",
            "audit-admit",
            "native",
            "native-child",
            "report",
        ),
    )
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--index", type=int)
    args = parser.parse_args()
    root = Path.cwd()
    if args.stage in ("child", "native-child"):
        if args.index is None:
            parser.error("child stage requires --index")
        if args.stage == "child":
            run_child(root, args.index, args.output)
        else:
            worker(root, args.index, args.output)
        return
    if args.index is not None:
        parser.error("--index is only for a fixed child")
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    if args.stage == "proof":
        require_source(root, fingerprint)
        args.output.mkdir(parents=True, exist_ok=False)
        save(
            args.output / "result.json",
            dict(fictional_proof(), head=head, source_fingerprint=fingerprint),
        )
    elif args.stage == "profile":
        require_proof(root, fingerprint)
        args.output.mkdir(parents=True, exist_ok=False)
        save(
            args.output / "result.json",
            dict(prior_profile(root), head=head, source_fingerprint=fingerprint),
        )
    elif args.stage == "admit":
        require_profile(root, fingerprint)
        args.output.mkdir(parents=True, exist_ok=False)
        save(args.output / "decision.json", own_forecast(root))
    elif args.stage == "own":
        run_own(root, args.output)
    elif args.stage == "audit-admit":
        require_own(root, fingerprint)
        args.output.mkdir(parents=True, exist_ok=False)
        save(args.output / "decision.json", audit_forecast(root))
    elif args.stage == "native":
        audit(root, args.output)
    else:
        report(root, args.output)


if __name__ == "__main__":
    main()
