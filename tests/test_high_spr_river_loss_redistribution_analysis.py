"""Independent synthetic checks for full-street additive reconciliation."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from high_spr_river_loss_redistribution.analysis import reconcile_pair  # noqa: E402


def _case(arm: str, turn: list[float], river: list[float]) -> dict[str, object]:
    return dict(
        game="high_dry_oop_a",
        arm=arm,
        work_label=40_000_000,
        readout="average",
        policy_sha256="a" if arm == "gamma2_control" else "b",
        exploitability_chips=sum(turn) + sum(river),
        turn_contribution_chips=sum(turn),
        river_contribution_chips=sum(river),
        turn_row_contributions_chips=turn,
        river_row_contributions_chips=river,
    )


def test_reconciles_both_streets_and_all_river_signs() -> None:
    old = _case("gamma2_control", [1, 0, 0, 0], [0, 2, 1, 0])
    new = _case("dcfr_1p5_0_1_linear_average", [0.5, 0, 0, 0], [0, 3, 0, 0])
    result = reconcile_pair(
        "high_dry_oop_a",
        old,
        new,
        [False, True, True, True],
        (0,),
        require_known_80m_delta=False,
    )
    assert result["turn_delta_chips"] == -0.5
    assert result["river_delta_chips"] == 0
    assert result["whole_delta_chips"] == -0.5
    assert result["ranking"]["selected_ids"] == [1, 2]


def test_rejects_missing_street_or_scalar_error() -> None:
    old = _case("gamma2_control", [1, 0], [0, 2])
    new = _case("dcfr_1p5_0_1_linear_average", [0.5, 0], [0, 3])
    new["exploitability_chips"] = 4.0
    with pytest.raises(ArithmeticError, match="reconciliation"):
        reconcile_pair(
            "high_dry_oop_a", old, new, [False, True], (), require_known_80m_delta=False
        )
    new["exploitability_chips"] = 3.5
    new["river_row_contributions_chips"] = [0, 3, 1]
    with pytest.raises(ArithmeticError, match="equal-length"):
        reconcile_pair(
            "high_dry_oop_a", old, new, [False, True], (), require_known_80m_delta=False
        )
