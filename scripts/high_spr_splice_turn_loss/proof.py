"""Fictional-only proof of turn ranking and three-policy reconciliation."""

import json
import os
import time
from pathlib import Path
from typing import Any

from high_spr_splice_turn_loss.analysis import reconcile_case
from high_spr_splice_turn_loss.gate import (
    SOURCE,
    clean_head,
    require_stage,
    source_fingerprint,
)
from high_spr_splice_turn_loss.rank import rank_turn


def _save(path: Path, record: dict[str, Any]) -> None:
    with path.open("x") as stream:
        json.dump(record, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())


def run(root: Path, output: Path) -> None:
    """Prove the declared signs/ties without opening a real game or policy."""
    head = clean_head(root)
    source = source_fingerprint(root)
    require_stage(root, SOURCE, "source_qualified", source)
    if output.exists():
        raise FileExistsError("retain any prior PR152 proof attempt")
    output.mkdir(parents=True)
    started = time.perf_counter()
    old = [0.1, 0.2, 0.0]
    new = [0.5, 0.1, 0.2]
    ranked = rank_turn(old, new, [True, True, False], (0,))
    if ranked["selected_ids"] != [0, 1] or abs(ranked["net_chips"] - 0.3) > 1e-12:
        raise ArithmeticError("fictional turn rank/reconciliation changed")
    control = dict(
        game="fictional",
        work_label=80,
        arm="gamma2_control",
        turn_row_contributions_chips=[0.2, 0.0, 0.0],
        river_row_contributions_chips=[0.0, 0.0, 0.3],
        exploitability_chips=0.5,
    )
    linear = dict(
        game="fictional",
        work_label=80,
        arm="dcfr_1p5_0_1_linear_average",
        turn_row_contributions_chips=old,
        river_row_contributions_chips=[0.0, 0.0, 0.4],
        exploitability_chips=0.7,
    )
    splice = dict(
        game="fictional",
        work_label=80,
        exact_row_contributions_chips=new,
        exploitability_chips=0.8,
        turn_contribution_chips=0.6,
        river_contribution_chips=0.2,
        control_exploitability_chips=0.5,
        linear_parent_exploitability_chips=0.7,
    )
    case = reconcile_case(control, linear, splice, [True, True, False], (0,))
    if case["ranking"]["concentration"] != "top_three_concentrated":
        raise ArithmeticError("fictional top-three rule changed")
    no_gross = rank_turn([0.2, 0.0], [0.1, 0.0], [True, True], ())
    if no_gross["concentration"] != "none":
        raise ArithmeticError("fictional zero-gross rule changed")
    rejected = False
    try:
        reconcile_case(
            control,
            linear,
            dict(splice, exact_row_contributions_chips=[0.5]),
            [True, True, False],
            (0,),
        )
    except ArithmeticError:
        rejected = True
    if not rejected:
        raise ArithmeticError("fictional altered row was accepted")
    _save(
        output / "result.json",
        dict(
            status="proved",
            head=head,
            source_fingerprint=source,
            fictional_only=True,
            real_policy_opened=False,
            altered_row_rejected=True,
            zero_gross_rejected_as_concentration=True,
            seconds=time.perf_counter() - started,
        ),
    )
