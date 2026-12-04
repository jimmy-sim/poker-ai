"""Fictional three-policy row accounting tests; no saved policy opens."""

import copy
from typing import Any

import pytest
from high_spr_splice_turn_loss.analysis import reconcile_case


def _fixture() -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    gamma_two = dict(
        game="fictional",
        work_label=80,
        arm="gamma2_control",
        turn_row_contributions_chips=[0.2, 0.0, 0.0],
        river_row_contributions_chips=[0.0, 0.0, 0.3],
        exploitability_chips=0.5,
    )
    gamma_one = dict(
        game="fictional",
        work_label=80,
        arm="dcfr_1p5_0_1_linear_average",
        turn_row_contributions_chips=[0.1, 0.2, 0.0],
        river_row_contributions_chips=[0.0, 0.0, 0.4],
        exploitability_chips=0.7,
    )
    splice = dict(
        game="fictional",
        work_label=80,
        exact_row_contributions_chips=[0.5, 0.1, 0.2],
        exploitability_chips=0.8,
        turn_contribution_chips=0.6,
        river_contribution_chips=0.2,
        control_exploitability_chips=0.5,
        linear_parent_exploitability_chips=0.7,
    )
    return gamma_two, gamma_one, splice


def test_three_policy_turn_reconciliation() -> None:
    control, parent, splice = _fixture()
    row = reconcile_case(control, parent, splice, [True, True, False], (0,))
    assert row["ranking"]["turn_rows"] == 2
    assert row["ranking"]["selected_ids"] == [0, 1]
    assert row["splice_minus_gamma_two_turn_chips"] == pytest.approx(0.4)
    assert row["ranking"]["net_chips"] == pytest.approx(0.3)
    assert row["max_reconciliation_error_chips"] < 1e-12


@pytest.mark.parametrize(
    ("arm", "field", "value"),
    [
        (0, "arm", "wrong"),
        (1, "game", "other"),
        (0, "turn_row_contributions_chips", [0.2]),
        (1, "river_row_contributions_chips", [0.0, 0.1, 0.3]),
        (2, "exact_row_contributions_chips", [0.5, -1e-11, 0.3]),
        (2, "control_exploitability_chips", 0.6),
    ],
)
def test_reconciliation_rejects_missing_or_altered_evidence(
    arm: int, field: str, value: object
) -> None:
    rows = list(_fixture())
    rows[arm] = copy.deepcopy(rows[arm])
    rows[arm][field] = value
    with pytest.raises(ArithmeticError):
        reconcile_case(rows[0], rows[1], rows[2], [True, True, False], (0,))
