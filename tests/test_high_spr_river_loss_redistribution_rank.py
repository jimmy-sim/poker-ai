"""Independent small-vector checks for the preregistered ranking semantics."""

import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from high_spr_river_loss_redistribution.rank import rank_river  # noqa: E402


def test_ranks_all_signs_ties_and_fixed_partition() -> None:
    result = rank_river(
        [0, 1, 1, 2, 2, 0, 0],
        [0, 3, 3, 1, 2, 0.5, 0],
        [False, True, True, True, True, True, True],
        (2, 3, 6),
    )
    assert [row["exact_info"] for row in result["positive"]] == [1, 2, 5]
    assert [row["exact_info"] for row in result["negative"]] == [3]
    assert [row["exact_info"] for row in result["zero"]] == [4, 6]
    assert result["selected_ids"] == [1, 2, 5, 3]
    assert result["river_rows"] == 6
    assert result["gross_positive_chips"] == 4.5
    assert result["gross_improvement_chips"] == 1
    assert result["net_chips"] == 3.5
    assert result["fixed_net_chips"] == 1
    assert result["outside_fixed_net_chips"] == 2.5
    assert result["fixed_gross_positive_chips"] == 2
    assert result["outside_fixed_gross_positive_chips"] == 2.5
    assert math.isclose(result["top1_positive_share"] or 0, 2 / 4.5)
    assert result["top10_positive_share"] == 1
    assert result["concentration"] == "concentrated"


def test_zero_gross_deterioration_and_diffuse_positive_mass() -> None:
    none = rank_river([0, 2, 2], [0, 2, 1], [False, True, True], ())
    assert none["concentration"] == "none"
    assert none["top10_positive_share"] is None
    assert none["selected_ids"] == [2]
    diffuse = rank_river([0] * 22, [1] * 22, [True] * 22, ())
    assert diffuse["concentration"] == "diffuse"
    assert diffuse["top10_positive_share"] == 10 / 22
    assert diffuse["selected_ids"] == [0, 1, 2]


@pytest.mark.parametrize(
    ("control", "candidate", "mask", "fixed"),
    [
        ([], [], [], ()),
        ([0], [], [True], ()),
        ([0], [0], [], ()),
        ([1], [1], [False], ()),
        ([0], [float("nan")], [True], ()),
        ([0], [-1e-9], [True], ()),
        ([1], [1], [False], ()),
        ([0], [0], [True], (1,)),
        ([0], [0], [True], (0, 0)),
    ],
)
def test_rejects_incomplete_or_altered_vectors(
    control: list[float],
    candidate: list[float],
    mask: list[bool],
    fixed: tuple[int, ...],
) -> None:
    with pytest.raises(ArithmeticError):
        rank_river(control, candidate, mask, fixed)
