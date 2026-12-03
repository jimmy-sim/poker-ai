"""Pure exact-row street selection; no scoring, training or saved-policy I/O."""

import numpy as np
from numpy.typing import NDArray

from poker_ai.finite import FloatArray


def splice(
    linear_turn: FloatArray,
    quadratic_river: FloatArray,
    legal: FloatArray,
    river_rows: NDArray[np.bool_],
) -> FloatArray:
    """Copy gamma-one turn and gamma-two river legal probabilities exactly.

    All input rows belong to one of these two streets; ``river_rows`` is the
    exact game's river mask. No policy interpolation, renormalization or
    reach weighting occurs. Probabilities use the same seat and legal menu.
    """
    if (
        linear_turn.ndim != 2
        or linear_turn.shape != quadratic_river.shape
        or linear_turn.shape != legal.shape
        or river_rows.shape != (linear_turn.shape[0],)
        or not np.all((legal == 0) | (legal == 1))
        or river_rows.dtype != np.bool_
        or not np.all(legal.any(axis=1))
    ):
        raise ArithmeticError("street splice exact row or legal layout changed")
    for parent in (linear_turn, quadratic_river):
        if (
            not np.all(np.isfinite(parent))
            or np.any(parent < 0)
            or np.any(parent[legal == 0] != 0)
            or np.any(np.abs(parent.sum(axis=1) - 1) > 1e-12)
        ):
            raise ArithmeticError("invalid saved parent policy")
    chosen: FloatArray = np.where(river_rows[:, None], quadratic_river, linear_turn)
    if (
        not np.array_equal(chosen[~river_rows], linear_turn[~river_rows])
        or not np.array_equal(chosen[river_rows], quadratic_river[river_rows])
        or np.any(np.abs(chosen.sum(axis=1) - 1) > 1e-12)
    ):
        raise ArithmeticError("street splice changed a selected parent row")
    return chosen
