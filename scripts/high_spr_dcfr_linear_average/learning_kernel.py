"""DCFR(1.5,0,1): identical regret path, linear strategy-mass discount."""

import numpy as np
from known_turn_standard_dcfr.learning_kernel import DiscountedTrainer

from poker_ai.postflop.controlled_training import ControlledTrainer


class LinearAverageTrainer(DiscountedTrainer):
    """Change only the existing mass discount from exponent two to one.

    At complete iteration t>=2, legal prior average mass is multiplied once
    by t/(t+1) before both target-pass masses are added. The inherited
    ``_apply`` keeps the signed regret increments and positive/negative
    DCFR discounts exactly as in the pinned historical learner. The current
    regret-matched policy must therefore follow the same trajectory.
    """

    def step(self) -> None:
        """Apply the frozen gamma-one mass recurrence around the same passes."""
        time_index = self.iteration + 1
        if time_index < 2:
            raise ValueError("linear-average DCFR step requires exact initialization")
        factor = time_index / (time_index + 1)
        legal = self.tree.legal > 0
        self.strategy_sum[legal] *= factor
        self.post_warm_strategy_sum[legal] *= factor
        ControlledTrainer.step(self)
        if not np.all(np.isfinite(self.strategy_sum)):
            raise ArithmeticError("nonfinite linear-average DCFR strategy mass")
        if not np.all(np.isfinite(self.post_warm_strategy_sum)):
            raise ArithmeticError("nonfinite linear-average post-warm mass")
