"""Frozen known-case strength classification from published own/native bytes."""

import json
import math
from pathlib import Path
from typing import Any

from high_spr_river_loss_redistribution.plan import FIXED_IDS, GAMES

from high_spr_street_splice.gate import (
    NATIVE,
    OWN,
    clean_head,
    require_stage,
    source_fingerprint,
)
from high_spr_street_splice.own import _save
from high_spr_street_splice.plan import WORK_LABELS


def decision(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Apply PR149's unchanged 80m known-development classification rule."""
    expected = [(game, work) for game in GAMES for work in WORK_LABELS]
    if [(row["game"], row["work_label"]) for row in rows] != expected:
        raise ArithmeticError("PR151 fixed four-case grid changed")
    finals = [row for row in rows if row["work_label"] == 80_000_000]
    pairs = []
    for row in finals:
        candidate = row["exploitability_fraction_initial_pot"]
        control = row["control_exploitability_chips"] / 4
        delta = candidate - control
        if (
            not all(math.isfinite(value) for value in (candidate, control, delta))
            or candidate < -1e-12
            or control < -1e-12
            or row["whole_coverage"] < 0
        ):
            raise ArithmeticError("invalid PR151 final score or coverage")
        pairs.append(
            dict(
                game=row["game"],
                control_pots=control,
                candidate_pots=candidate,
                candidate_minus_control_pots=delta,
                relative_reduction=(control - candidate) / control if control else None,
                absolute_pass=(
                    row["whole_coverage"] >= 0.95
                    and row["recall_violations"] == 0
                    and candidate <= 0.01
                ),
                paired_gain_pass=(delta <= -0.00005 and candidate <= 0.9 * control),
            )
        )
    positive = all(pair["absolute_pass"] and pair["paired_gain_pass"] for pair in pairs)
    negative = any(
        not pair["absolute_pass"] or pair["candidate_minus_control_pots"] > 0.00005
        for pair in pairs
    )
    return dict(
        classification="positive"
        if positive
        else "negative"
        if negative
        else "inconclusive",
        pairs=pairs,
        worst_case_delta_pots=max(
            pair["candidate_minus_control_pots"] for pair in pairs
        ),
        paired_range_pots=[
            min(pair["candidate_minus_control_pots"] for pair in pairs),
            max(pair["candidate_minus_control_pots"] for pair in pairs),
        ],
    )


def report(root: Path, output: Path) -> None:
    """Bind all four complete own scores to four independent scalar checks."""
    head = clean_head(root)
    source = source_fingerprint(root)
    require_stage(root, OWN, "own_published", source)
    require_stage(root, NATIVE, "native_audited", source)
    if output.exists():
        raise FileExistsError("retain prior PR151 fixed report")
    own = json.loads((root / OWN / "result.json").read_bytes())
    native = json.loads((root / NATIVE / "result.json").read_bytes())
    if (
        own["status"] != "completed"
        or native["status"] != "completed"
        or len(own["rows"]) != 4
        or len(native["rows"]) != 4
    ):
        raise ArithmeticError("PR151 complete published own/native grid required")
    for row, check in zip(own["rows"], native["rows"], strict=True):
        if (
            row["game"] != check["game"]
            or row["work_label"] != check["work_label"]
            or row["policy_receipt"]["policy_sha256"] != check["own_policy_sha256"]
            or check["native"]["maximum_error_chips"] >= 1e-9
            or len(row["selected_rows"]) != len(FIXED_IDS[row["game"]])
            or [x["exact_info"] for x in row["selected_rows"]]
            != list(FIXED_IDS[row["game"]])
            or row["maximum_accounting_error_chips"] >= 1e-9
            or abs(
                row["turn_contribution_chips"]
                + row["river_contribution_chips"]
                - row["exploitability_chips"]
            )
            >= 1e-9
        ):
            raise ArithmeticError("PR151 published case/audit/row identity changed")
    outcome = decision(own["rows"])
    output.mkdir(parents=True)
    _save(
        output / "result.json",
        dict(
            status="completed",
            head=head,
            source_fingerprint=source,
            **outcome,
            cases=[
                dict(
                    game=row["game"],
                    work_label=row["work_label"],
                    candidate_chips=row["exploitability_chips"],
                    control_chips=row["control_exploitability_chips"],
                    linear_parent_chips=row["linear_parent_exploitability_chips"],
                    turn_chips=row["turn_contribution_chips"],
                    river_chips=row["river_contribution_chips"],
                    policy_sha256=row["policy_receipt"]["policy_sha256"],
                    native_error_chips=check["native"]["maximum_error_chips"],
                )
                for row, check in zip(own["rows"], native["rows"], strict=True)
            ],
        ),
    )
