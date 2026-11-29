"""Independent fictional DCFR arithmetic, with no real poker input."""

from typing import Any

import numpy as np
from numpy.random import PCG64, Generator

from known_turn_standard_dcfr.learning_kernel import DiscountedTrainer
from poker_ai.evaluation.opponent_learning_contexts import software_context
from poker_ai.postflop.controlled_training import (
    ControlledTrainer,
    Rules,
    expected_pass,
)


def fictional_math() -> dict[str, Any]:
    """Compute t=2 manually on both target passes and check work/RNG."""
    tree = software_context(0).scoring["coarse"].partition
    control = ControlledTrainer(
        tree,
        Generator(PCG64(0)),
        traversal="full",
        rules=Rules("signed", "linear", "linear"),
        average_phase="opponent_pass",
        average_mass="chance_own_reach",
    )
    candidate = DiscountedTrainer(tree, Generator(PCG64(0)))
    control.initialize_exact()
    candidate.initialize_exact()
    if (
        control.iteration != 1
        or candidate.iteration != 1
        or control.nodes_visited != candidate.nodes_visited
        or not np.array_equal(control.regrets, candidate.regrets)
        or not np.array_equal(control.strategy_sum, candidate.strategy_sum)
        or not np.array_equal(control.current_policy, candidate.current_policy)
    ):
        raise ArithmeticError("fictional uniform initialization differs")
    expected_regrets = candidate.regrets.copy()
    expected_mass = candidate.strategy_sum.copy()
    expected_post = np.zeros_like(expected_mass)
    expected_mass[tree.legal > 0] *= (2.0 / 3.0) ** 2
    positive_factor = 2.0**1.5 / (1.0 + 2.0**1.5)
    for target in (0, 1):
        policy = tree.normalize(np.maximum(expected_regrets, 0.0))
        updates = expected_pass(tree, policy, target)
        for key, values in updates.regrets.items():
            row = candidate.lookup[key]
            expected_regrets[row, : len(values)] += values
        for owned_row in np.flatnonzero(tree.owners == target):
            for action in np.flatnonzero(tree.legal[owned_row] > 0):
                value = expected_regrets[owned_row, action]
                expected_regrets[owned_row, action] = value * (
                    positive_factor if value >= 0 else 0.5
                )
        for key, values in updates.averages.items():
            row = candidate.lookup[key]
            expected_mass[row, : len(values)] += values
            expected_post[row, : len(values)] += values
    candidate.step()
    control.step()
    regret_error = float(np.max(np.abs(candidate.regrets - expected_regrets)))
    average_error = float(np.max(np.abs(candidate.strategy_sum - expected_mass)))
    post_warm_error = float(
        np.max(np.abs(candidate.post_warm_strategy_sum - expected_post))
    )
    tree.validate_policy(candidate.current_policy)
    tree.validate_policy(candidate.average_policy)
    if (
        max(regret_error, average_error, post_warm_error) > 1e-12
        or candidate.iteration != control.iteration
        or candidate.nodes_visited != control.nodes_visited
        or candidate.rng.bit_generator.state != control.rng.bit_generator.state
        or np.array_equal(candidate.strategy_sum, control.strategy_sum)
    ):
        raise ArithmeticError("fictional DCFR update, charge or RNG differs")
    return dict(
        status="proof_passed",
        fixture="fictional signal game",
        rule="DCFR(1.5,0,2)",
        positive_factor_iteration_2=positive_factor,
        negative_factor_iteration_2=0.5,
        prior_average_factor_iteration_2=(2.0 / 3.0) ** 2,
        regret_error=regret_error,
        average_error=average_error,
        post_warm_error=post_warm_error,
        charged_nodes_each=candidate.nodes_visited,
        rng_equal=True,
        real_policy_opened=False,
    )
