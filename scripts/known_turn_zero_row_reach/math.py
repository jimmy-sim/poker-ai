"""Exact row identities and fixed reach-weighted selection for PR126."""

import math
from typing import cast

import numpy as np
import numpy.typing as npt

from poker_ai.finite import FloatArray

BoolArray = npt.NDArray[np.bool_]


def changed_rows(
    control: FloatArray,
    candidate: FloatArray,
    whole: FloatArray,
    late_mass: FloatArray,
    legal: FloatArray,
) -> tuple[BoolArray, BoolArray, FloatArray]:
    """Verify the frozen intervention and return exact changed/zero masks.

    Rows index exact acting information; columns index concrete legal actions.
    Total variation is half the L1 distance of two legal probability rows.
    """
    if (
        control.ndim != 2
        or any(x.shape != control.shape for x in (candidate, whole, late_mass, legal))
        or any(
            not bool(np.all(np.isfinite(x)))
            for x in (control, candidate, whole, late_mass, legal)
        )
        or not bool(np.all((legal == 0) | (legal == 1)))
        or bool(np.any(late_mass < 0))
    ):
        raise ArithmeticError("zero-row input shape, legality or finite mass changed")
    mask = cast(BoolArray, legal == 1)
    for policy in (control, candidate, whole):
        if (
            bool(np.any(policy < 0))
            or bool(np.any(policy[~mask] != 0))
            or not bool(np.allclose(policy.sum(axis=1), 1, rtol=0, atol=1e-12))
        ):
            raise ArithmeticError("saved legal policy invalid")
    if bool(np.any(late_mass[~mask] != 0)):
        raise ArithmeticError("nonlegal late mass changed")
    zero = cast(BoolArray, np.sum(late_mass, axis=1) == 0)
    changed = np.asarray(np.any(candidate != control, axis=1), dtype=np.bool_)
    if (
        bool(np.any(changed & ~zero))
        or not np.array_equal(candidate[~zero], control[~zero])
        or not np.array_equal(candidate[zero], whole[zero])
    ):
        raise ArithmeticError("candidate differs outside frozen zero-row anchor")
    tv = np.asarray(0.5 * np.sum(np.abs(candidate - control), axis=1), dtype=np.float64)
    if bool(np.any(tv[~changed] != 0)) or bool(np.any(~np.isfinite(tv))):
        raise ArithmeticError("invalid exact row total variation")
    return changed, zero, tv


def fixed_selection(
    changed: BoolArray,
    streets: list[str],
    tv: FloatArray,
    candidate_prefix: FloatArray,
    control_prefix: FloatArray,
    candidate_counterfactual: FloatArray,
    control_counterfactual: FloatArray,
) -> tuple[list[int], list[int]]:
    """Pick fixed top-three turn/top-five river and separate CF maxima.

    Ties break by exact information index. Counterfactual-reach maxima
    outside the main selection are extra completeness rows, not replacements.
    """
    count = len(changed)
    arrays = (
        tv,
        candidate_prefix,
        control_prefix,
        candidate_counterfactual,
        control_counterfactual,
    )
    if len(streets) != count or any(len(x) != count for x in arrays):
        raise ArithmeticError("changed-row ranking length changed")
    if any(bool(np.any(~np.isfinite(x))) or bool(np.any(x < 0)) for x in arrays):
        raise ArithmeticError("changed-row ranking reach invalid")
    selected: list[int] = []
    extra: list[int] = []
    for street, limit in (("TURN", 3), ("RIVER", 5)):
        rows = [i for i, label in enumerate(streets) if label == street and changed[i]]
        rows.sort(
            key=lambda i: (-max(candidate_prefix[i], control_prefix[i]) * tv[i], i)
        )
        chosen = rows[:limit]
        selected.extend(chosen)
        if rows:
            cf = min(
                rows,
                key=lambda i: (
                    -max(candidate_counterfactual[i], control_counterfactual[i]),
                    i,
                ),
            )
            if cf not in chosen:
                extra.append(cf)
    return selected, extra


def descriptive_class(
    changed: BoolArray,
    candidate_prefix: FloatArray,
    control_prefix: FloatArray,
    candidate_gain: FloatArray,
    control_gain: FloatArray,
) -> str:
    """Classify fixed-policy trace equality without claiming causal edits."""
    if any(
        len(x) != len(changed)
        for x in (candidate_prefix, control_prefix, candidate_gain, control_gain)
    ):
        raise ArithmeticError("diagnostic classification length changed")
    if not bool(np.any(changed)):
        return "not resolved"
    reachable = bool(
        np.any((candidate_prefix[changed] > 1e-12) | (control_prefix[changed] > 1e-12))
    )
    if not reachable:
        return "saved-path unreachable"
    delta = candidate_gain - control_gain
    absolute = math.fsum(abs(float(value)) for value in delta)
    signed = math.fsum(float(value) for value in delta)
    if absolute <= 1e-9:
        return "trace-insensitive within tolerance"
    if abs(signed) <= 1e-9:
        return "offsetting trace changes"
    return "not resolved"


def legal_row_vectors(values: FloatArray, widths: list[int]) -> list[list[float]]:
    """Retain every exact row's concrete legal action values in index order."""
    if (
        values.ndim != 2
        or len(widths) != values.shape[0]
        or any(width < 1 or width > values.shape[1] for width in widths)
    ):
        raise ArithmeticError("complete legal row-vector shape changed")
    rows = [values[index, :width].tolist() for index, width in enumerate(widths)]
    if any(not math.isfinite(value) for row in rows for value in row):
        raise ArithmeticError("complete legal row-vector value nonfinite")
    return rows
