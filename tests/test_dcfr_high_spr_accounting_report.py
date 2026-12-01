"""Frozen two-case high-SPR strength classification examples."""

import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from dcfr_high_spr_accounting.plan import (  # noqa: E402
    CANDIDATE,
    CONTROL,
    GAMES,
    LABELS,
)
from dcfr_high_spr_accounting.report import decision, paired  # noqa: E402


def final_cases() -> list[dict[str, Any]]:
    """One final-average matched pair for each fixed known game."""
    return [
        dict(
            game=game,
            arm=arm,
            seed=0,
            work_label=LABELS[-1],
            readout="linear_average" if arm == CONTROL else "average",
            exploitability_fraction_initial_pot=value,
            whole_coverage=1.0,
            recall_violations=0,
        )
        for game in GAMES
        for arm, value in ((CONTROL, 0.02), (CANDIDATE, 0.005))
    ]


def test_positive_requires_both_known_paired_gains() -> None:
    rows = final_cases()
    assert decision(rows)["classification"] == "positive"
    candidate = next(
        row for row in rows if row["game"] == GAMES[0] and row["arm"] == CANDIDATE
    )
    candidate["whole_coverage"] = 0.94
    assert decision(rows)["classification"] == "negative"


def test_small_unimproved_pair_is_inconclusive_and_large_regression_negative() -> None:
    rows = final_cases()
    control = next(
        row for row in rows if row["game"] == GAMES[0] and row["arm"] == CONTROL
    )
    control["exploitability_fraction_initial_pot"] = 0.005
    assert decision(rows)["classification"] == "inconclusive"
    control["exploitability_fraction_initial_pot"] = 0.003
    assert decision(rows)["classification"] == "negative"


def test_all_eight_checkpoint_pairs_require_identical_charged_work() -> None:
    rows = [
        dict(
            game=game,
            work_label=work,
            readout="linear_average"
            if arm == CONTROL and readout == "average"
            else readout,
            arm=arm,
            actual_node_work=work + 12,
            exploitability_fraction_initial_pot=0.01,
        )
        for game in GAMES
        for work in LABELS
        for readout in ("current", "average")
        for arm in (CONTROL, CANDIDATE)
    ]
    assert len(paired(rows)) == 8
    rows[1]["actual_node_work"] = LABELS[0] + 13
    with pytest.raises(ArithmeticError, match="charged work"):
        paired(rows)
