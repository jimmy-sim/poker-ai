"""Synthetic selection and immutable-input guards for the final residual map."""

from pathlib import Path

import pytest
from dcfr_final_residual_map.admission import forecast
from dcfr_final_residual_map.own import fixed_rows, prior_case
from dcfr_final_residual_map.plan import contract
from known_turn_standard_dcfr.plan import ARM, GAMES


def test_published_contract_and_clock() -> None:
    """The new plan opens the pinned inputs but no row or policy outcome."""
    root = Path(__file__).resolve().parents[1]
    data = contract(root)
    assert tuple(data["games"]) == GAMES
    assert len(data["policy_paths"]) == 4
    assert forecast(root)["status"] == "admitted"


def test_fixed_row_union_keeps_zero_and_rejects_missing() -> None:
    """Control-ranked rows cannot be swapped after candidate inspection."""
    report = {"diagnostics": [{"game": GAMES[0], "exact_info": i} for i in range(10)]}
    assert fixed_rows(report, GAMES[0]) == set(range(10))
    report["diagnostics"].pop()
    with pytest.raises(ArithmeticError):
        fixed_rows(report, GAMES[0])


def test_prior_case_requires_one_exact_final_average() -> None:
    """Reject duplicate or wrong-label captures without scoring a game."""
    case = {
        "game": GAMES[0],
        "arm": ARM,
        "readout": "average",
        "work_label": 40_000_000,
        "seed": 0,
    }
    assert prior_case({"cases": [case]}, GAMES[0], ARM) is case
    with pytest.raises(ArithmeticError):
        prior_case({"cases": [case, case]}, GAMES[0], ARM)
    with pytest.raises(ArithmeticError):
        prior_case({"cases": [dict(case, seed=1)]}, GAMES[0], ARM)
