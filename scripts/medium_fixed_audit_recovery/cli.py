"""Thin entry point for the fixed issue #184 data-only stage processes."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if sys.path[0] == str(Path(__file__).resolve().parent):
    sys.path.pop(0)  # Do not shadow stdlib `profile` with this package's module.
sys.path.insert(0, str(ROOT / "scripts"))

from medium_fixed_audit_recovery.archive import prepare  # noqa: E402
from medium_fixed_audit_recovery.audit import audit_arm  # noqa: E402
from medium_fixed_audit_recovery.plan import INPUT  # noqa: E402
from medium_fixed_audit_recovery.profile import (  # noqa: E402
    admit,
    profile_arm,
    proof,
)
from medium_fixed_audit_recovery.summary import assemble  # noqa: E402


def main() -> None:
    """Dispatch one named stage; ownership and watchdogs live in the operator."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "stage",
        choices=("input", "proof", "profile-arm", "admit", "audit-arm", "assemble"),
    )
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--index", type=int)
    parser.add_argument("--wall-seconds", type=float)
    parser.add_argument("--peak-rss", type=int)
    args = parser.parse_args()
    index: int | None = args.index
    if args.stage in ("profile-arm", "audit-arm"):
        if index is None or not 0 <= index < 8:
            parser.error("arm stage requires --index 0..7")
    elif args.index is not None:
        parser.error("only arm stages accept --index")
    if args.stage == "assemble" and (
        args.wall_seconds is None or args.peak_rss is None
    ):
        parser.error("assemble requires --wall-seconds and --peak-rss")
    if args.stage != "assemble" and (
        args.wall_seconds is not None or args.peak_rss is not None
    ):
        parser.error("only assemble accepts wall and RSS measurements")
    if args.stage == "input":
        if args.output.resolve() != (ROOT / INPUT).resolve():
            parser.error("input output must be the fixed repository input folder")
        prepare(ROOT)
    elif args.stage == "proof":
        proof(ROOT, args.output)
    elif args.stage == "profile-arm":
        assert index is not None
        profile_arm(ROOT, index, args.output)
    elif args.stage == "admit":
        admit(ROOT, args.output)
    elif args.stage == "audit-arm":
        assert index is not None
        audit_arm(ROOT, index, args.output)
    else:
        assemble(
            ROOT, args.output, wall_seconds=args.wall_seconds, peak_rss=args.peak_rss
        )


if __name__ == "__main__":
    main()
