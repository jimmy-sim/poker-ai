"""Apply the frozen issue #170 performance gates to every completed own cell."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from medium_fixed_opponent_transfer.gate import (
    OWN,
    RETURNS,
    require_own,
    source_fingerprint,
)
from medium_fixed_opponent_transfer.plan import GAMES, LABELS
from medium_fixed_opponent_transfer.returns import STYLES, save

POT = 36


def score_row(root: Path, game_index: int, arm_offset: int) -> dict[str, Any]:
    """Read only the authenticated published 80m own average scalar/support."""
    index = 2 * game_index + arm_offset
    summary: dict[str, Any] = json.loads(
        (root / OWN / "study" / f"path{index:02d}" / "summary.json").read_bytes()
    )
    readout = "linear_average" if arm_offset == 0 else "average"
    captures = [
        row
        for row in summary["captures"]
        if row["metadata"]["work_label"] == LABELS[-1]
        and row["metadata"]["readout"] == readout
    ]
    if len(captures) != 1:
        raise ArithmeticError("final own score missing")
    row = captures[0]
    value = row["score"]["metrics"]["exact_exploitability_chips"] / POT
    support = row["support"]["whole"]["all"]["uniform_reach_fraction"]
    if not math.isfinite(value) or value < 0 or not 0 <= support <= 1:
        raise ArithmeticError("nonfinite exploitability or invalid whole coverage")
    return dict(
        exploitability_pots=value,
        whole_coverage=support,
        recall_violations=summary["recall_violations"],
        policy_sha256=row["receipt"]["policy_sha256"],
        charged_work=row["metadata"]["total_work"],
    )


def classify(root: Path) -> dict[str, Any]:
    """Retain all twelve paired cells, fixed equal weighting and full classification."""
    fingerprint = source_fingerprint(root)
    require_own(root, fingerprint)
    outcome: dict[str, Any] = json.loads((root / RETURNS / "result.json").read_bytes())
    if outcome["status"] != "completed" or len(outcome["rows"]) != 4:
        raise ArithmeticError("complete own exact-return process required")
    games = []
    cells = []
    for index, name in enumerate(GAMES):
        s, d = score_row(root, index, 0), score_row(root, index, 1)
        published = json.loads((root / RETURNS / f"{name}.json").read_bytes())
        if published["game"] != name or len(published["opponents"]) != 3:
            raise ArithmeticError("published own paired game missing")
        pair = d["exploitability_pots"] - s["exploitability_pots"]
        games.append(
            dict(game=name, signed=s, candidate=d, paired_exploitability_pots=pair)
        )
        for style, row in zip(STYLES, published["opponents"], strict=True):
            if row["opponent"] != style:
                raise ArithmeticError("fixed opponent order changed")
            cells.append(
                dict(
                    game=name,
                    opponent=style,
                    signed_chips=row["signed_chips"],
                    candidate_chips=row["candidate_chips"],
                    difference_chips=row["difference_chips"],
                    difference_pots=row["difference_chips"] / POT,
                )
            )
    gains = [row["paired_exploitability_pots"] for row in games]
    returns = [row["difference_pots"] for row in cells]
    abs_ok = all(
        row["candidate"]["exploitability_pots"] <= 0.01
        and row["candidate"]["whole_coverage"] >= 0.95
        and row["candidate"]["recall_violations"] == 0
        for row in games
    )
    improving = [index for index, gain in enumerate(gains) if gain <= -0.001]
    paired_ok = (
        len(improving) >= 3
        and any(index in (0, 2) for index in improving)
        and any(index in (1, 3) for index in improving)
        and all(gain <= 0.001 for gain in gains)
    )
    return_floor = all(value >= -0.01 for value in returns)
    mean = math.fsum(returns) / 12
    positive = abs_ok and paired_ok and return_floor and mean >= 0.01
    negative = not abs_ok or any(gain > 0.001 for gain in gains) or not return_floor
    return dict(
        status="positive" if positive else "negative" if negative else "inconclusive",
        games=games,
        cells=cells,
        equal_weight_mean_difference_pots=mean,
        gates=dict(
            candidate_absolute_and_coverage=abs_ok,
            paired_exploitability=paired_ok,
            return_floor=return_floor,
            mean_return=mean >= 0.01,
        ),
        interpretation="four dependent trained physical-card development games",
    )


def write_classification(root: Path) -> None:
    """Create the one frozen classification file before own publication."""
    save(root / RETURNS / "classification.json", classify(root))
