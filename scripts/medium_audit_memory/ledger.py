"""Independent root-to-terminal edge-product return for one fixed opponent."""

from __future__ import annotations

import math

from poker_ai.postflop.tree import Policy, SpotTree


def forward_return(
    tree: SpotTree, policy: Policy, tolerance: float = 1e-10
) -> tuple[float, float]:
    """Return seat-1 chip value and terminal mass from the weighted game root.

    The tree's chance edges already encode original joint range weights, blocked
    cards and uniformly legal rivers. Terminal payoff is seat 0's net chips, so
    seat 1 gets its negative. This does not call the learner's value routine.
    """
    tree.validate_policy(policy)
    value_terms: list[float] = []
    mass_terms: list[float] = []
    pending = [(0, 1.0)]
    while pending:
        index, reach = pending.pop()
        state = tree.states[index]
        if state.terminal:
            if (
                state.dealer is None
                or abs(state.payoff + state.dealer.net_payoffs[1]) > tolerance
            ):
                raise ArithmeticError("terminal zero-sum payoff changed")
            value_terms.append(reach * -state.payoff)
            mass_terms.append(reach)
            continue
        probabilities = (
            tree.chance_probabilities[index]
            if state.chance
            else policy[tree.information[index]]
        )
        if (
            len(probabilities) != len(tree.children[index])
            or any(not math.isfinite(p) or p < 0 or p > 1 for p in probabilities)
            or abs(math.fsum(probabilities) - 1) > tolerance
        ):
            raise ArithmeticError("invalid legal action or chance distribution")
        pending.extend(
            (child, reach * probability)
            for child, probability in zip(
                tree.children[index], probabilities, strict=True
            )
            if probability
        )
    mass = math.fsum(mass_terms)
    if abs(mass - 1) > tolerance:
        raise ArithmeticError("terminal probability mass changed")
    return math.fsum(value_terms), mass
