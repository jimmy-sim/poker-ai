"""Independent tiny-tree checks for the prospectively fixed DCFR order."""

import copy
import sys
from pathlib import Path

import numpy as np
from numpy.random import PCG64, Generator

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from known_turn_standard_dcfr.learning_kernel import DiscountedTrainer  # noqa: E402

from poker_ai.evaluation.opponent_learning_contexts import software_context  # noqa: E402
from poker_ai.postflop.controlled_training import expected_pass  # noqa: E402
from poker_ai.training.mccfr import Updates  # noqa: E402


def test_complete_second_iteration_matches_manual_two_target_reference() -> None:
    """Both targets see the freshly updated regret policy, not future mass."""
    tree = software_context(0).scoring["coarse"].partition
    solver = DiscountedTrainer(tree, Generator(PCG64(0)))
    solver.initialize_exact()
    first_regrets = solver.regrets.copy()
    first_mass = solver.strategy_sum.copy()
    assert not np.any(solver.post_warm_strategy_sum)
    first_rng = copy.deepcopy(solver.rng.bit_generator.state)
    expected_regrets = first_regrets.copy()
    expected_mass = first_mass.copy()
    expected_mass[tree.legal > 0] *= (2.0 / 3.0) ** 2
    expected_post = np.zeros_like(first_mass)
    positive = 2.0**1.5 / (1.0 + 2.0**1.5)
    for target in (0, 1):
        policy = tree.normalize(np.maximum(expected_regrets, 0.0))
        updates = expected_pass(tree, policy, target)
        for key, value in updates.regrets.items():
            row = solver.lookup[key]
            expected_regrets[row, : len(value)] += value
        owned = np.flatnonzero(tree.owners == target)
        for owned_row in owned:
            for action in np.flatnonzero(tree.legal[owned_row] > 0):
                value = expected_regrets[owned_row, action]
                expected_regrets[owned_row, action] = value * (
                    positive if value >= 0.0 else 0.5
                )
        for key, value in updates.averages.items():
            row = solver.lookup[key]
            expected_mass[row, : len(value)] += value
            expected_post[row, : len(value)] += value
    solver.step()
    np.testing.assert_allclose(solver.regrets, expected_regrets, rtol=0, atol=1e-12)
    np.testing.assert_allclose(solver.strategy_sum, expected_mass, rtol=0, atol=1e-12)
    np.testing.assert_allclose(
        solver.post_warm_strategy_sum, expected_post, rtol=0, atol=1e-12
    )
    assert np.all(solver.post_warm_strategy_sum >= 0)
    assert solver.iteration == 2
    assert solver.nodes_visited == 4 * len(tree.player)
    assert solver.rng.bit_generator.state == first_rng
    tree.validate_policy(solver.current_policy)
    tree.validate_policy(solver.average_policy)


def test_step_requires_shared_exact_initialization() -> None:
    tree = software_context(0).scoring["coarse"].partition
    solver = DiscountedTrainer(tree, Generator(PCG64(0)))
    with np.testing.assert_raises_regex(ValueError, "initialization"):
        solver.step()


def test_signed_discount_covers_zero_update_owned_rows_and_padding() -> None:
    tree = software_context(0).scoring["coarse"].partition
    solver = DiscountedTrainer(tree, Generator(PCG64(0)))
    solver.initialize_exact()
    owned = np.flatnonzero(tree.owners == 0)
    assert len(owned) > 0
    row = int(owned[0])
    legal = np.flatnonzero(tree.legal[row] > 0)
    assert len(legal) >= 2
    solver.regrets[row, legal[0]] = 3.0
    solver.regrets[row, legal[1]] = -4.0
    prior = solver.regrets.copy()
    solver._apply(Updates({}, {}, 0), 0, 2)
    positive = 2.0**1.5 / (1.0 + 2.0**1.5)
    assert solver.regrets[row, legal[0]] == 3.0 * positive
    assert solver.regrets[row, legal[1]] == -2.0
    np.testing.assert_array_equal(
        solver.regrets[tree.legal <= 0], prior[tree.legal <= 0]
    )
    np.testing.assert_array_equal(
        solver.regrets[tree.owners == 1], prior[tree.owners == 1]
    )
