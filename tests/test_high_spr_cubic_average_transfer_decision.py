"""Boundary tests for the frozen four-input cubic-average decision."""

import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from high_spr_cubic_average_transfer.plan import (  # noqa: E402
    CANDIDATE,
    CONTROL,
    GAMES,
)
from high_spr_cubic_average_transfer.report import decision  # noqa: E402


def cases(differences: tuple[float, ...]) -> list[dict[str, Any]]:
    """Build complete fictional final averages with 0.002-pot controls."""
    rows: list[dict[str, Any]] = []
    for game, difference in zip(GAMES, differences, strict=True):
        for arm, score in (
            (CONTROL, 0.002),
            (CANDIDATE, 0.002 + difference),
        ):
            rows.append(
                dict(
                    game=game,
                    arm=arm,
                    seed=0,
                    work_label=80_000_000,
                    readout="average",
                    exploitability_fraction_initial_pot=score,
                    whole_coverage=1.0,
                    recall_violations=0,
                )
            )
    return rows


def test_three_practical_relative_gains_and_tolerated_fourth_are_positive() -> None:
    rows = cases((-0.00021, -0.00021, -0.00021, 0.00004))
    outcome = decision(rows)
    assert outcome["classification"] == "positive"
    assert outcome["historical_0_001_pot_gain_count"] == 0
    assert outcome["by_game"][GAMES[0]]["relative_gain"] >= 0.1


def test_material_regression_is_negative_even_with_three_gains() -> None:
    rows = cases((-0.0003, -0.0003, -0.0003, 0.000051))
    assert decision(rows)["classification"] == "negative"


def test_too_few_practical_gains_is_inconclusive() -> None:
    rows = cases((-0.0002, -0.0002, -0.00001, 0.0))
    assert decision(rows)["classification"] == "inconclusive"


def test_absolute_coverage_failure_is_negative() -> None:
    rows = cases((-0.0002, -0.0002, -0.0002, 0.0))
    next(row for row in rows if row["arm"] == CANDIDATE)["whole_coverage"] = 0.94
    assert decision(rows)["classification"] == "negative"


def test_incomplete_grid_is_rejected() -> None:
    rows = cases((-0.0002, -0.0002, -0.0002, 0.0))
    try:
        decision(rows[:-1])
    except ArithmeticError:
        pass
    else:
        raise AssertionError("missing final candidate must be rejected")
