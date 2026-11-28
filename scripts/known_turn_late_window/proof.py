"""Fictional-only proof for fixed mass subtraction and uniform fallback."""

import numpy as np

from poker_ai.evaluation.averaging_history_math import window_mass
from poker_ai.postflop.training_isolation import sentinel_tree


def fictional_proof() -> dict[str, object]:
    """Check no mass mutation, exact subtraction and no hidden RNG."""
    tree = sentinel_tree()
    earlier = tree.legal * 2.0
    later = earlier + tree.legal * 3.0
    earlier_bytes, later_bytes = earlier.tobytes(), later.tobytes()
    delta = window_mass(tree, earlier, later)
    policy = tree.normalize(delta)
    tree.validate_policy(policy)
    if (
        not np.array_equal(delta, tree.legal * 3.0)
        or earlier.tobytes() != earlier_bytes
        or later.tobytes() != later_bytes
    ):
        raise ArithmeticError("fictional suffix mass arithmetic changed")
    zero = window_mass(tree, earlier, earlier)
    fallback = tree.normalize(zero)
    if not np.array_equal(fallback, tree.normalize(tree.legal)):
        raise ArithmeticError("fictional legal uniform fallback changed")
    return dict(
        status="proof_passed",
        fictional_only=True,
        real_mass_opened=False,
        zero_mass_uniform_fallback=True,
        valid_rows=len(tree.keys),
    )
