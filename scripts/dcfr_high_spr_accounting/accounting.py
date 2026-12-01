"""Capture-only, independently rounded DCFR mass check on a fixed policy."""

import math
from typing import Any

import numpy as np
from dcfr_mass_accounting_diagnostic.analyze import decimal_project

from poker_ai.finite import ArrayTree, FloatArray


def project_and_check(
    tree: ArrayTree,
    warm: FloatArray,
    running: FloatArray,
    post_warm: FloatArray,
    iteration: int,
    saved_average: FloatArray,
) -> tuple[FloatArray, dict[str, Any]]:
    """Audit the original saved policy without changing learner state.

    The original absolute recurrence bound is applied to an independently
    projected mass. The historical running mass and its normalized policy are
    retained; a strict separate probability-distance check protects the saved
    policy from an accounting-only change. All mass units are strategy weights.
    """
    if iteration < 2 or any(
        item.shape != tree.legal.shape
        for item in (warm, running, post_warm, saved_average)
    ):
        raise ArithmeticError("invalid fixed DCFR accounting shape or iteration")
    legal = tree.legal > 0
    for item in (warm, running, post_warm):
        if (
            not np.all(np.isfinite(item))
            or np.any(item < 0)
            or np.any(item[~legal] != 0)
        ):
            raise ArithmeticError("nonfinite, negative or illegal DCFR mass")
    tree.validate_policy(saved_average)
    if not np.array_equal(tree.normalize(running), saved_average):
        raise ArithmeticError("historical saved average policy changed")
    projected = np.zeros_like(running)
    for row, action in np.argwhere(legal):
        projected[row, action] = decimal_project(
            float(warm[row, action]), float(post_warm[row, action]), iteration
        )
    if not np.all(np.isfinite(projected)) or np.any(projected[legal] < 0):
        raise ArithmeticError("nonfinite or negative projected DCFR mass")
    running_totals = running.sum(axis=1)
    projected_totals = projected.sum(axis=1)
    if (
        not np.all(np.isfinite(running_totals))
        or not np.all(np.isfinite(projected_totals))
        or np.any(running_totals <= 0)
        or np.any(projected_totals <= 0)
    ):
        raise ArithmeticError("nonpositive or nonfinite DCFR mass row")
    factor = (2 / (iteration + 1)) ** 2
    expected = warm * factor + post_warm
    historical_residual = np.abs(running[legal] - expected[legal])
    projected_residual = np.abs(projected[legal] - expected[legal])
    if not np.all(np.isfinite(projected_residual)) or np.any(
        projected_residual > 1e-12
    ):
        raise ArithmeticError("original DCFR projected mass guard failed")
    distance = np.abs(saved_average[legal] - tree.normalize(projected)[legal])
    if not np.all(np.isfinite(distance)) or np.any(distance >= 1e-12):
        raise ArithmeticError("saved DCFR average differs from projected mass")
    if not len(distance) or not math.isfinite(float(np.max(historical_residual))):
        raise ArithmeticError("empty or nonfinite DCFR mass evidence")
    return projected, dict(
        legal_entries=int(np.count_nonzero(legal)),
        historical_over_original_guard=int(
            np.count_nonzero(historical_residual > 1e-12)
        ),
        historical_max_absolute_residual=float(np.max(historical_residual)),
        projected_over_original_guard=0,
        projected_max_absolute_residual=float(np.max(projected_residual)),
        saved_policy_max_absolute_difference=float(np.max(distance)),
        nonfinite_entries=0,
        negative_entries=0,
        nonpositive_or_nonfinite_rows=0,
    )
