"""Fictional-only arithmetic proof for a linear DCFR average."""

from typing import Any

import numpy as np
from known_turn_standard_dcfr.learning_kernel import DiscountedTrainer
from numpy.random import PCG64, Generator

from high_spr_dcfr_linear_average.learning_kernel import LinearAverageTrainer
from poker_ai.evaluation.opponent_learning_contexts import software_context
from poker_ai.postflop.controlled_training import expected_pass


def fictional_math() -> dict[str, Any]:
    """Check manual t=2 masses and unchanged five-step regret trajectory."""
    tree = software_context(0).scoring["coarse"].partition
    linear = LinearAverageTrainer(tree, Generator(PCG64(0)))
    quadratic = DiscountedTrainer(tree, Generator(PCG64(0)))
    linear.initialize_exact()
    quadratic.initialize_exact()
    warm = linear.strategy_sum.copy()
    mass = warm.copy()
    mass[tree.legal > 0] *= 2 / 3
    regrets = linear.regrets.copy()
    for target in (0, 1):
        updates = expected_pass(tree, tree.normalize(np.maximum(regrets, 0)), target)
        for key, values in updates.regrets.items():
            regrets[linear.lookup[key], : len(values)] += values
        positive = 2**1.5 / (1 + 2**1.5)
        for row in np.flatnonzero(tree.owners == target):
            for action in np.flatnonzero(tree.legal[row] > 0):
                value = regrets[row, action]
                regrets[row, action] = value * (positive if value >= 0 else 0.5)
        for key, values in updates.averages.items():
            mass[linear.lookup[key], : len(values)] += values
    linear.step()
    quadratic.step()
    mass_error = float(np.max(np.abs(linear.strategy_sum - mass)))
    regret_error = float(np.max(np.abs(linear.regrets - regrets)))
    if mass_error > 1e-12 or regret_error > 1e-12:
        raise ArithmeticError("manual gamma-one fictional update failed")
    for _ in range(4):
        linear.step()
        quadratic.step()
        if (
            not np.array_equal(linear.regrets, quadratic.regrets)
            or not np.array_equal(linear.current_policy, quadratic.current_policy)
            or linear.nodes_visited != quadratic.nodes_visited
            or linear.rng.bit_generator.state != quadratic.rng.bit_generator.state
        ):
            raise ArithmeticError("fictional gamma-one current path diverged")
        expected = warm * (2 / (linear.iteration + 1)) + linear.post_warm_strategy_sum
        if not np.allclose(linear.strategy_sum, expected, rtol=0, atol=1e-12):
            raise ArithmeticError("fictional gamma-one warm recurrence failed")
    return dict(
        status="proof_passed",
        fixture="fictional signal game",
        mass_error=mass_error,
        regret_error=regret_error,
        current_path_equal=True,
        charged_work=linear.nodes_visited,
        rng_equal=True,
        real_policy_opened=False,
    )
