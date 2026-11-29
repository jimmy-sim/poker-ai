"""One fixed zero-late-mass row substitution with no tunable weight."""

from typing import cast

import numpy as np
import numpy.typing as npt

from poker_ai.finite import FloatArray


def anchor(
    unanchored: FloatArray,
    whole: FloatArray,
    late_mass: FloatArray,
    legal: FloatArray,
) -> tuple[FloatArray, npt.NDArray[np.bool_]]:
    """Copy whole policy exactly where legal late mass sums to zero.

    All arrays have information rows by legal-action columns. Nonlegal
    probabilities and mass must be zero; each policy row sums to one.
    No epsilon or near-zero threshold is used.
    """
    legal_mask = cast(npt.NDArray[np.bool_], legal == 1)
    if (
        unanchored.shape != whole.shape
        or unanchored.shape != late_mass.shape
        or unanchored.shape != legal.shape
        or unanchored.ndim != 2
        or not bool(np.all(np.isfinite(unanchored)))
        or not bool(np.all(np.isfinite(whole)))
        or not bool(np.all(np.isfinite(late_mass)))
        or not bool(np.all((legal == 0) | (legal == 1)))
        or bool(np.any(late_mass < 0))
        or bool(np.any(unanchored < 0))
        or bool(np.any(whole < 0))
        or bool(np.any(late_mass[~legal_mask] != 0))
        or bool(np.any(unanchored[~legal_mask] != 0))
        or bool(np.any(whole[~legal_mask] != 0))
        or not bool(np.allclose(unanchored.sum(axis=1), 1, rtol=0, atol=1e-12))
        or not bool(np.allclose(whole.sum(axis=1), 1, rtol=0, atol=1e-12))
    ):
        raise ArithmeticError("fixed zero-mass input policy or legal mass invalid")
    zero = cast(npt.NDArray[np.bool_], np.sum(late_mass, axis=1) == 0)
    if not bool(np.any(zero)) or not bool(np.any(~zero)):
        raise ArithmeticError("fixed intervention requires both support types")
    candidate = cast(FloatArray, np.where(zero[:, None], whole, unanchored))
    if (
        not np.array_equal(candidate[zero], whole[zero])
        or not np.array_equal(candidate[~zero], unanchored[~zero])
        or bool(np.any(candidate[~legal_mask] != 0))
        or not bool(np.allclose(candidate.sum(axis=1), 1, rtol=0, atol=1e-12))
    ):
        raise ArithmeticError("zero-row anchor copy identity failed")
    return candidate, zero
