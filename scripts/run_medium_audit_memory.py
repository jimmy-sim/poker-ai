"""Run one declared issue #172 recovery stage without changing prior evidence."""

from __future__ import annotations

import argparse
from pathlib import Path

from medium_audit_memory.child import one_case
from medium_audit_memory.process import admit, run_children
from medium_audit_memory.proof import prove
from medium_fixed_opponent_transfer.returns import save


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "stage", choices=("child", "proof", "profile", "admit", "audit")
    )
    parser.add_argument("args", nargs="*")
    parser.add_argument("--score-blind", action="store_true")
    parser.add_argument("--audit", action="store_true")
    request = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    if request.stage == "child":
        if len(request.args) != 3 or request.score_blind == request.audit:
            parser.error("child needs game index, arm index, output and one mode")
        save(
            Path(request.args[2]),
            one_case(
                root,
                int(request.args[0]),
                int(request.args[1]),
                score_blind=request.score_blind,
                events=Path(request.args[2]).with_suffix(".events.jsonl"),
            ),
        )
    elif request.stage == "proof":
        if len(request.args) != 1:
            parser.error("proof needs output directory")
        prove(root, Path(request.args[0]))
    elif request.stage in ("profile", "audit"):
        if len(request.args) != 1:
            parser.error("stage needs output directory")
        run_children(
            root, Path(request.args[0]), score_blind=request.stage == "profile"
        )
    else:
        if len(request.args) != 1:
            parser.error("admission needs output directory")
        admit(root, Path(request.args[0]))


if __name__ == "__main__":
    main()
