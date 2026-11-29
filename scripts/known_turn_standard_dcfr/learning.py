"""Full expected exact-turn learning with the frozen DCFR(1.5,0,2) rule."""

import copy
from collections.abc import Callable, Sequence

from medium_dry_full.learning import Capture, FullPoint, guard
from numpy.random import PCG64, Generator

from known_turn_standard_dcfr.learning_kernel import DiscountedTrainer
from poker_ai.finite import ArrayTree
from poker_ai.postflop.controlled_training import ControlledTrainer, Rules
from poker_ai.postflop.river_study import Deadline

RULES = Rules("signed", "uniform", "uniform")


def observe(
    solver: ControlledTrainer,
    labels: Sequence[int],
    capture: Capture,
    deadline: Deadline,
) -> None:
    """Capture first complete target-pair crossings without mutating training.

    A full pass charges each tree node, including zero-reach nodes. The
    regret-and-average update differs from the historical linear path.
    """
    if (
        not labels
        or list(labels) != sorted(set(labels))
        or any(type(label) is not int or label <= 0 for label in labels)
        or solver.iteration != 1
        or solver.nodes_visited != solver.initialization_visits
        or solver.initialization_visits != 2 * len(solver.tree.player)
        or solver.traversal != "full"
        or solver.average_phase != "opponent_pass"
        or solver.average_mass != "chance_own_reach"
        or solver.rules != RULES
    ):
        raise ValueError("fresh prescribed standard-DCFR learner required")
    initial_rng = copy.deepcopy(solver.rng.bit_generator.state)
    pending = list(labels)
    previous, last = 0, solver.nodes_visited
    while pending:
        deadline.check()
        if solver.rng.bit_generator.state != initial_rng:
            raise ArithmeticError("full traversal consumed RNG")
        crossed = tuple(label for label in pending if label <= solver.nodes_visited)
        if crossed:
            if any(previous >= label for label in crossed):
                raise ArithmeticError("missed first full-pair work crossing")
            before = guard(solver)
            capture(
                FullPoint(
                    crossed,
                    solver.iteration,
                    previous,
                    solver.nodes_visited,
                    last,
                    before,
                ),
                solver,
                {
                    "current": solver.current_policy.copy(),
                    "average": solver.average_policy.copy(),
                },
            )
            if guard(solver) != before:
                raise ArithmeticError("standard-DCFR observer mutated training state")
            pending = [label for label in pending if label not in crossed]
        if pending:
            previous = solver.nodes_visited
            solver.step()
            last = solver.nodes_visited - previous
            if last != 2 * len(solver.tree.player):
                raise ArithmeticError("full-pair node charge changed")


def train(
    tree: ArrayTree,
    labels: Sequence[int],
    deadline: Deadline,
    capture: Capture,
    warm_capture: Callable[[ControlledTrainer], None] | None = None,
) -> ControlledTrainer:
    """Run one deterministic path; the explicit PCG64(0) is never sampled."""
    solver = DiscountedTrainer(tree, Generator(PCG64(0)))
    solver.initialize_exact()
    if warm_capture is not None:
        before = guard(solver)
        warm_capture(solver)
        if guard(solver) != before:
            raise ArithmeticError("warm observer mutated standard-DCFR state")
    observe(solver, labels, capture, deadline)
    return solver
