"""Independent fictional checks for exact-row ranking and concentration."""

import pytest
from exact_turn_residual_concentration.math import (
    classify_signed,
    rank_street,
    validate_streets,
)
from exact_turn_residual_concentration.proof import fictional_proof


def test_fictional_tie_and_accounting_proof() -> None:
    proof = fictional_proof()
    assert proof["real_policy_opened"] is False
    assert proof["top_infos"] == [2, 8, 3, 9, 10]
    assert proof["total_chips"] == 1.75


def test_rank_uses_only_eligible_street_and_rejects_outside_gain() -> None:
    values = [0.0] * 8340
    values[7] = 1.0
    values[3] = 1.0
    values[8] = 0.5
    ranked = rank_street(values, 2.5, [3, 7, 8, 9, 10, 11])
    assert ranked["top_infos"] == [3, 7, 8, 9, 10]
    assert ranked["top_five_share"] == 1.0
    assert ranked["eligible_row_count"] == 6
    with pytest.raises(ArithmeticError, match="outside eligible"):
        rank_street(values, 2.5, [7, 8, 9, 10, 11])


def test_rank_rejects_missing_row_nonfinite_negative_and_wrong_total() -> None:
    values = [0.0] * 8340
    values[0] = 1.0
    with pytest.raises(ArithmeticError, match="street contribution"):
        rank_street(values, 1.0, [0, 1, 1, 2, 3])
    with pytest.raises(ArithmeticError, match="do not equal"):
        rank_street(values, 2.0, [0, 1, 2, 3, 4])
    values[0] = float("nan")
    with pytest.raises(ArithmeticError, match="nonfinite"):
        rank_street(values, 1.0, [0, 1, 2, 3, 4])
    values[0] = -0.1
    with pytest.raises(ArithmeticError, match="negative"):
        rank_street(values, 1.0, [0, 1, 2, 3, 4])


def test_street_overlap_and_classifier_boundaries() -> None:
    turn = [0.0] * 8340
    river = [0.0] * 8340
    turn[3] = 1.0
    river[5] = 0.5
    validate_streets(turn, river, 1.5)
    river[3] = 0.1
    with pytest.raises(ArithmeticError, match="overlap"):
        validate_streets(turn, river, 1.6)
    assert classify_signed([0.5] * 4 + [0.0] * 4) == "concentrated"
    assert classify_signed([0.5] * 3 + [0.0] * 5) == "mixed"
    assert classify_signed([0.5] + [0.0] * 7) == "diffuse"
    with pytest.raises(ArithmeticError, match="eight valid"):
        classify_signed([0.5] * 7)
