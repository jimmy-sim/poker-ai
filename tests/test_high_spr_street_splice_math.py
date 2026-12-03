"""Fictional pure-policy checks for the prospective street selection rule."""

import numpy as np
import pytest
from high_spr_street_splice.math import splice


def test_splice_copies_exact_turn_and_river_rows() -> None:
    turn = np.array([[0.2, 0.8], [0.3, 0.7], [0.6, 0.4]])
    river = np.array([[0.9, 0.1], [0.4, 0.6], [0.1, 0.9]])
    legal = np.ones((3, 2), dtype=np.float64)
    mask = np.array([False, True, True])
    result = splice(turn, river, legal, mask)
    assert np.array_equal(result, np.array([[0.2, 0.8], [0.4, 0.6], [0.1, 0.9]]))
    assert np.array_equal(turn, np.array([[0.2, 0.8], [0.3, 0.7], [0.6, 0.4]]))
    assert np.array_equal(river, np.array([[0.9, 0.1], [0.4, 0.6], [0.1, 0.9]]))


@pytest.mark.parametrize(
    "turn,river,legal,mask",
    [
        ([[1.0, 0.0]], [[1.0, 0.0]], [[True, True]], []),
        ([[1.0, 0.0]], [[1.0, 0.0]], [[False, False]], [False]),
        ([[1.0, 0.0]], [[0.5, 0.5]], [[True, False]], [False]),
        ([[1.1, -0.1]], [[1.0, 0.0]], [[True, True]], [False]),
        ([[float("nan"), 0.0]], [[1.0, 0.0]], [[True, True]], [False]),
        ([[0.5, 0.4]], [[1.0, 0.0]], [[True, True]], [False]),
    ],
)
def test_splice_rejects_bad_rows(
    turn: list[list[float]],
    river: list[list[float]],
    legal: list[list[bool]],
    mask: list[bool],
) -> None:
    with pytest.raises(ArithmeticError):
        splice(
            np.array(turn),
            np.array(river),
            np.array(legal, dtype=np.float64),
            np.array(mask, dtype=np.bool_),
        )
