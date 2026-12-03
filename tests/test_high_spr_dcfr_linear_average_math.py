"""Independent tiny-tree checks for the prospective gamma-one DCFR update."""

import copy
import sys
from pathlib import Path

import numpy as np
from numpy.random import PCG64, Generator

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from high_spr_dcfr_linear_average.learning_kernel import (  # noqa: E402
    LinearAverageTrainer,
)
from known_turn_standard_dcfr.learning_kernel import DiscountedTrainer  # noqa: E402

from poker_ai.evaluation.opponent_learning_contexts import software_context  # noqa: E402
from poker_ai.postflop.controlled_training import expected_pass  # noqa: E402


def test_gamma_one_second_iteration_matches_manual_two_target_reference() -> None:
    """Discount only prior mass; both target passes keep original regret rule."""
    tree = software_context(0).scoring["coarse"].partition
    solver = LinearAverageTrainer(tree, Generator(PCG64(0)))
    solver.initialize_exact()
    regrets = solver.regrets.copy()
    mass = solver.strategy_sum.copy()
    mass[tree.legal > 0] *= 2 / 3
    post = np.zeros_like(mass)
    initial_rng = copy.deepcopy(solver.rng.bit_generator.state)
    positive = 2.0**1.5 / (1.0 + 2.0**1.5)
    for target in (0, 1):
        policy = tree.normalize(np.maximum(regrets, 0.0))
        updates = expected_pass(tree, policy, target)
        for key, values in updates.regrets.items():
            regrets[solver.lookup[key], : len(values)] += values
        owned = np.flatnonzero(tree.owners == target)
        for row in owned:
            for action in np.flatnonzero(tree.legal[row] > 0):
                value = regrets[row, action]
                regrets[row, action] = value * (positive if value >= 0 else 0.5)
        for key, values in updates.averages.items():
            mass_row = solver.lookup[key]
            mass[mass_row, : len(values)] += values
            post[mass_row, : len(values)] += values
    solver.step()
    np.testing.assert_allclose(solver.regrets, regrets, rtol=0, atol=1e-12)
    np.testing.assert_allclose(solver.strategy_sum, mass, rtol=0, atol=1e-12)
    np.testing.assert_allclose(solver.post_warm_strategy_sum, post, rtol=0, atol=1e-12)
    assert solver.iteration == 2
    assert solver.nodes_visited == 4 * len(tree.player)
    assert solver.rng.bit_generator.state == initial_rng


def test_gamma_one_preserves_historical_current_regret_path() -> None:
    """Different averaging mass cannot alter any regret-matched current policy."""
    tree = software_context(0).scoring["coarse"].partition
    candidate = LinearAverageTrainer(tree, Generator(PCG64(0)))
    control = DiscountedTrainer(tree, Generator(PCG64(0)))
    candidate.initialize_exact()
    control.initialize_exact()
    for _ in range(5):
        np.testing.assert_array_equal(candidate.regrets, control.regrets)
        np.testing.assert_array_equal(candidate.current_policy, control.current_policy)
        assert candidate.nodes_visited == control.nodes_visited
        assert candidate.rng.bit_generator.state == control.rng.bit_generator.state
        candidate.step()
        control.step()
    np.testing.assert_array_equal(candidate.regrets, control.regrets)
    np.testing.assert_array_equal(candidate.current_policy, control.current_policy)
    assert candidate.nodes_visited == control.nodes_visited


def test_gamma_one_warm_and_post_warm_mass_reconcile() -> None:
    """Warm contribution is 2/(t+1), with nonnegative direct post-warm mass."""
    tree = software_context(0).scoring["coarse"].partition
    solver = LinearAverageTrainer(tree, Generator(PCG64(0)))
    solver.initialize_exact()
    warm = solver.strategy_sum.copy()
    for _ in range(5):
        solver.step()
        expected = warm * (2 / (solver.iteration + 1)) + solver.post_warm_strategy_sum
        np.testing.assert_allclose(solver.strategy_sum, expected, rtol=0, atol=1e-12)
        assert np.all(solver.post_warm_strategy_sum >= 0)


def test_gamma_one_requires_shared_initialization() -> None:
    tree = software_context(0).scoring["coarse"].partition
    solver = LinearAverageTrainer(tree, Generator(PCG64(0)))
    with np.testing.assert_raises_regex(ValueError, "initialization"):
        solver.step()
