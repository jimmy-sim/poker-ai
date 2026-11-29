"""Run one ordered stage of the fixed serial resource preflight."""

import argparse
from pathlib import Path

from known_turn_clipped_transfer.native import save
from known_turn_streaming_preflight.child import run as run_child
from known_turn_streaming_preflight.forecast import forecast
from known_turn_streaming_preflight.gate import (
    clean_head,
    require_proof,
    require_source,
    source_fingerprint,
)
from known_turn_streaming_preflight.own import run as run_own
from known_turn_streaming_preflight.proof import fictional_proof
from known_turn_streaming_preflight.report import report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("proof", "admit", "own", "child", "report"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--index", type=int)
    args = parser.parse_args()
    root = Path.cwd()
    if args.stage == "child":
        if args.index is None:
            parser.error("child requires --index")
        run_child(root, args.index, args.output)
        return
    if args.index is not None:
        parser.error("--index is only for one fixed child")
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
        require_proof(root, fingerprint)
        args.output.mkdir(parents=True, exist_ok=False)
        save(args.output / "decision.json", forecast(root))
    elif args.stage == "own":
        run_own(root, args.output)
    else:
        report(root, args.output)


if __name__ == "__main__":
    main()
