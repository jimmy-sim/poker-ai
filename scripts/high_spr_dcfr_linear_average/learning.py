"""Deterministic full-pass gamma-one learning with inherited regret updates."""

from collections.abc import Callable, Sequence

from known_turn_standard_dcfr.learning import observe
from medium_dry_full.learning import Capture, guard
from numpy.random import PCG64, Generator

from high_spr_dcfr_linear_average.learning_kernel import LinearAverageTrainer
from poker_ai.finite import ArrayTree
from poker_ai.postflop.controlled_training import ControlledTrainer
from poker_ai.postflop.river_study import Deadline


def train(
    tree: ArrayTree,
    labels: Sequence[int],
    deadline: Deadline,
    capture: Capture,
    warm_capture: Callable[[ControlledTrainer], None] | None = None,
) -> LinearAverageTrainer:
    """Run one fresh PCG64(0)-labeled path without consuming an RNG draw."""
    solver = LinearAverageTrainer(tree, Generator(PCG64(0)))
    solver.initialize_exact()
    if warm_capture is not None:
        before = guard(solver)
        warm_capture(solver)
        if guard(solver) != before:
            raise ArithmeticError("warm observer mutated gamma-one training state")
    observe(solver, labels, capture, deadline)
    return solver
