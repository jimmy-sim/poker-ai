"""Frozen known-template strength classification examples."""

import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from dcfr_80m_template_survey.plan import CANDIDATE, CONTROL, GAMES, LABELS  # noqa: E402
from dcfr_80m_template_survey.report import decision, paired  # noqa: E402


def final_cases() -> list[dict[str, Any]]:
    """Build one matched final-average row per fixed arm/game."""
    rows = []
    for game in GAMES:
        for arm, value in ((CONTROL, 0.02), (CANDIDATE, 0.005)):
            rows.append(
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
            )
    return rows


def test_positive_requires_all_absolute_and_cross_template_improvement() -> None:
    rows = final_cases()
    assert decision(rows)["classification"] == "positive"
    for row in rows:
        if row["game"] == GAMES[0] and row["arm"] == CANDIDATE:
            row["whole_coverage"] = 0.94
    assert decision(rows)["classification"] == "negative"


def test_small_non_regression_without_three_improvements_is_inconclusive() -> None:
    rows = final_cases()
    for row in rows:
        if row["game"] in GAMES[:2] and row["arm"] == CONTROL:
            row["exploitability_fraction_initial_pot"] = 0.005
    assert decision(rows)["classification"] == "inconclusive"


def test_all_checkpoint_pairs_require_identical_charged_work() -> None:
    rows = []
    for game in GAMES:
        for work in LABELS:
            for readout in ("current", "average"):
                for arm in (CONTROL, CANDIDATE):
                    rows.append(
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
                    )
    assert len(paired(rows)) == 16
    rows[1]["actual_node_work"] = LABELS[0] + 13
    with pytest.raises(ArithmeticError, match="charged work"):
        paired(rows)
