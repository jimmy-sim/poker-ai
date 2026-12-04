"""Fictional-only tests for the frozen exact-turn ranking rule."""

import math

import pytest
from high_spr_splice_turn_loss.rank import rank_turn


def test_turn_rank_preserves_signs_ties_and_fixed_group() -> None:
    ranked = rank_turn(
        [0.0, 0.2, 0.1, 0.0, 0.3, 0.0],
        [0.2, 0.4, 0.0, 0.0, 0.1, 9.0],
        [True, True, True, True, True, False],
        (1, 3),
    )
    assert [row["exact_info"] for row in ranked["positive"]] == [0, 1]
    assert [row["exact_info"] for row in ranked["negative"]] == [4, 2]
    assert [row["exact_info"] for row in ranked["zero"]] == [3]
    assert ranked["selected_ids"] == [0, 1, 4, 2]
    assert ranked["turn_rows"] == 5
    assert math.isclose(ranked["gross_positive_chips"], 0.4)
    assert math.isclose(ranked["gross_improvement_chips"], 0.3)
    assert math.isclose(ranked["net_chips"], 0.1)
    assert math.isclose(ranked["fixed_net_chips"], 0.2)
    assert ranked["concentration"] == "top_three_concentrated"


def test_zero_gross_is_inconclusive_without_row_substitution() -> None:
    ranked = rank_turn([0.1, 0.0], [0.0, 0.0], [True, True], (1,))
    assert ranked["concentration"] == "none"
    assert ranked["top3_positive_share"] is None
    assert ranked["selected_ids"] == [0]


@pytest.mark.parametrize(
    ("old", "new", "mask", "fixed"),
    [
        ([], [], [], ()),
        ([0.0], [], [True], ()),
        ([0.0], [0.0], [False], ()),
        ([0.0], [0.0], [True], (1,)),
        ([0.0], [0.0], [True], (0, 0)),
        ([0.0, 0.1], [0.0, 0.0], [True, False], ()),
        ([0.0], [float("nan")], [True], ()),
        ([0.0], [-1e-11], [True], ()),
    ],
)
def test_rank_rejects_missing_or_altered_rows(
    old: list[float], new: list[float], mask: list[bool], fixed: tuple[int, ...]
) -> None:
    with pytest.raises(ArithmeticError):
        rank_turn(old, new, mask, fixed)
