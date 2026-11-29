"""Fixed full expected DCFR update for isolated known-turn research.

The published protocol uses signed regret matching, unweighted regret and
strategy-mass increments, DCFR(1.5, 0, 2) discounts, and complete target-pair
work accounting. This module does not replace historical learners.
"""

import numpy as np
from numpy.random import Generator

from poker_ai.finite import ArrayTree
from poker_ai.postflop.controlled_training import ControlledTrainer, Rules
from poker_ai.training.mccfr import Updates


class DiscountedTrainer(ControlledTrainer):
    """Alternating full passes with fixed signed-regret and average discounts.

    At complete iteration t>=2, add each target's unweighted counterfactual
    regret increment, then discount its accumulated positive regrets by
    t^1.5/(1+t^1.5) and negative regrets by 1/2. The previous legal strategy
    mass is discounted once by (t/(t+1))^2 before both new unweighted masses
    are added. Payoffs and regret signs inherit ``expected_pass``: player 0's
    utility is positive and player 1's is its negative. Exact t=1 uniform
    initialization is shared with the historical control and charged 2N nodes.
    """

    def __init__(self, tree: ArrayTree, rng: Generator) -> None:
        super().__init__(
            tree,
            rng,
            traversal="full",
            rules=Rules("signed", "uniform", "uniform"),
            average_phase="opponent_pass",
            average_mass="chance_own_reach",
        )
        # Diagnostic-only mass from t>=2. Tracking its own nonnegative
        # recurrence avoids cancellation when extracting the tiny discounted
        # t=1 contribution from a cumulative strategy sum.
        self.post_warm_strategy_sum = np.zeros_like(tree.legal)

    def _apply(self, updates: Updates, target: int, iteration: int) -> None:
        super()._apply(updates, target, iteration)
        if iteration == 1:
            return
        for key, values in updates.averages.items():
            self.post_warm_strategy_sum[self.lookup[key], : len(values)] += values
        time_power = float(iteration) ** 1.5
        positive_factor = time_power / (1.0 + time_power)
        owned = np.flatnonzero(self.tree.owners == target)
        values = self.regrets[owned]
        factors = np.where(values >= 0.0, positive_factor, 0.5)
        self.regrets[owned] = np.where(
            self.tree.legal[owned] > 0, values * factors, values
        )
        if not np.all(np.isfinite(self.regrets[owned])):
            raise ArithmeticError("nonfinite DCFR signed regret")

    def step(self) -> None:
        time_index = self.iteration + 1
        if time_index < 2:
            raise ValueError("DCFR step requires exact uniform initialization")
        factor = (time_index / (time_index + 1)) ** 2
        self.strategy_sum[self.tree.legal > 0] *= factor
        self.post_warm_strategy_sum[self.tree.legal > 0] *= factor
        super().step()
        if not np.all(np.isfinite(self.strategy_sum)):
            raise ArithmeticError("nonfinite DCFR strategy sum")
        if not np.all(np.isfinite(self.post_warm_strategy_sum)):
            raise ArithmeticError("nonfinite post-warm mass")
