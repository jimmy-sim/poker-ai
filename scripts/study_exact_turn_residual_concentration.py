"""Thin gated entrypoint for the four fixed diagnostic stages."""

import argparse
from pathlib import Path

from exact_turn_residual_concentration.forecast import forecast
from exact_turn_residual_concentration.gate import (
    OWN,
    clean_head,
    require_proof,
    require_source,
    source_fingerprint,
)
from exact_turn_residual_concentration.plan import contract
from exact_turn_residual_concentration.proof import fictional_proof
from exact_turn_residual_concentration.report import summarize
from exact_turn_residual_concentration.trace import run
from known_turn_clipped_transfer.native import save
from river_generalization.gate import require_archive


def main() -> None:
    """Create one never-overwritten stage output under exact-source guards."""
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("proof", "admit", "trace", "report"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    contract(root)
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    output: Path = args.output.resolve()
    if args.stage == "proof":
        require_source(root, fingerprint)
        result = dict(fictional_proof(), head=head, source_fingerprint=fingerprint)
        output.mkdir(parents=True, exist_ok=False)
        save(output / "result.json", result)
    elif args.stage == "admit":
        require_proof(root, fingerprint)
        output.mkdir(parents=True, exist_ok=False)
        save(output / "decision.json", forecast(root))
    elif args.stage == "trace":
        run(root, output)
    else:
        require_archive(root, root / OWN, "diagnosis_published", fingerprint)
        result = summarize(root)
        output.mkdir(parents=True, exist_ok=False)
        save(output / "report.json", result)


if __name__ == "__main__":
    main()
