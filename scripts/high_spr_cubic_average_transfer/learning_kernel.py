"""Isolated DCFR(1.5, 0, 3) average; historical regret updates stay intact."""

import numpy as np
from known_turn_standard_dcfr.learning_kernel import DiscountedTrainer

from poker_ai.postflop.controlled_training import ControlledTrainer


class CubicAverageTrainer(DiscountedTrainer):
    """Discount existing legal mass by ``(t/(t+1))^3`` before target passes.

    A complete iteration is target 0 then target 1 at the same chance-own
    reach convention as the historical gamma-two trainer. Its regret update
    remains inherited from ``DiscountedTrainer._apply``. Each player payoff
    and regret sign therefore use the original zero-sum tree convention.
    """

    def step(self) -> None:
        t = self.iteration + 1
        if t < 2:
            raise ValueError("cubic-average step requires exact initialization")
        legal = self.tree.legal > 0
        factor = (t / (t + 1)) ** 3
        self.strategy_sum[legal] *= factor
        self.post_warm_strategy_sum[legal] *= factor
        ControlledTrainer.step(self)
        if not np.all(np.isfinite(self.strategy_sum)):
            raise ArithmeticError("nonfinite cubic-average strategy mass")
        if not np.all(np.isfinite(self.post_warm_strategy_sum)):
            raise ArithmeticError("nonfinite cubic-average post-warm mass")
