"""Exact hero returns against fixed, legal-observation-only opponents.

Tree terminal payoffs are seat-0 net chips. A seat-1 hero therefore receives
their negation. All root values include original chance and action weights.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Literal

from saved_policy_capability.spot import observation_actions

from poker_ai.abstraction.actions import ActionAbstraction
from poker_ai.engine import ActionKind, Observation
from poker_ai.postflop.tree import Policy, SpotTree

Style = Literal["passive", "pressure", "uniform"]
STYLES: tuple[Style, ...] = ("passive", "pressure", "uniform")
MASS_TOLERANCE = 1e-10
VALUE_TOLERANCE_CHIPS = 1e-9


def opponent_row(
    observed: Observation,
    abstraction: ActionAbstraction,
    menu: tuple[int, ...],
    style: Style,
) -> tuple[float, ...]:
    """Choose only from the opponent's supported legal observation menu."""
    if style not in STYLES:
        raise ValueError("unknown frozen opponent style")
    concrete = observation_actions(observed, abstraction)
    if not concrete or tuple(code for code, _ in concrete) != menu:
        raise ArithmeticError("opponent observation/menu mismatch")
    if style == "uniform":
        return (1 / len(concrete),) * len(concrete)
    chosen: int | None = None
    if style == "pressure":
        raises = [
            (index, action.amount or 0)
            for index, (_, action) in enumerate(concrete)
            if action.kind == ActionKind.RAISE_TO
        ]
        if raises:
            chosen = max(raises, key=lambda item: item[1])[0]
    if chosen is None:
        chosen = next(
            (
                index
                for index, (_, action) in enumerate(concrete)
                if action.kind in (ActionKind.CHECK, ActionKind.CALL)
            ),
            None,
        )
    if chosen is None:
        raise ArithmeticError("opponent has no supported check/call")
    return tuple(float(index == chosen) for index in range(len(concrete)))


def fixed_policy(tree: SpotTree, saved: Policy, hero: int, style: Style) -> Policy:
    """Replace only nonhero rows, observing the acting seat at every decision."""
    if hero not in (0, 1):
        raise ValueError("hero must be a game seat")
    tree.validate_policy(saved)
    result: list[tuple[float, ...]] = []
    for info, (owner, menu) in enumerate(zip(tree.owners, tree.menus, strict=True)):
        state = tree.states[tree.representatives[info]]
        if state.dealer is None or state.actor != owner:
            raise ArithmeticError("decision representative changed")
        observed = state.dealer.observe(owner)
        concrete = observation_actions(observed, tree.spot.rules.action_abstraction)
        if tuple(code for code, _ in concrete) != menu:
            raise ArithmeticError("saved/observed legal menu mismatch")
        result.append(
            saved[info]
            if owner == hero
            else opponent_row(observed, tree.spot.rules.action_abstraction, menu, style)
        )
    policy = tuple(result)
    tree.validate_policy(policy)
    return policy


def checked_game(tree: SpotTree, name: str, hero: int) -> None:
    """Check published game geometry, chance mass, cards and chip ledger."""
    spot = tree.spot
    if (
        name
        not in (
            "high_dry_oop_a",
            "high_wet_ip_a",
            "high_dry_oop_b",
            "high_wet_ip_b",
        )
        or spot.name != name
        or hero not in (0, 1)
        or spot.pot != 4
        or spot.stacks != (198, 198)
        or spot.worlds != 44 * len(spot.joint)
        or abs(math.fsum(weight for _, _, weight in spot.joint) - 1) > MASS_TOLERANCE
    ):
        raise ArithmeticError("published high-SPR game geometry changed")
    for first, second, _ in spot.joint:
        cards = spot.board + spot.ranges[0][first].cards + spot.ranges[1][second].cards
        if len(set(cards)) != 8:
            raise ArithmeticError("blocked cards in weighted joint")
    for state in tree.states:
        if (
            state.chance
            and abs(math.fsum(state.chance_probabilities) - 1) > MASS_TOLERANCE
        ):
            raise ArithmeticError("chance row does not normalize")
        if state.terminal:
            if state.dealer is None or state.payoff != state.dealer.net_payoffs[0]:
                raise ArithmeticError("terminal does not reconcile to seat-0 ledger")
            if sum(state.dealer.net_payoffs) != 0:
                raise ArithmeticError("terminal violates zero sum")


def exact_hero_return(tree: SpotTree, policy: Policy, hero: int) -> tuple[float, float]:
    """Return hero net chips and terminal mass from independent tree directions."""
    if hero not in (0, 1):
        raise ValueError("invalid hero seat")
    values = tree.values(policy)
    reach = tree.reaches(policy)
    mass = math.fsum(reach[i] for i, state in enumerate(tree.states) if state.terminal)
    if abs(mass - 1) > MASS_TOLERANCE:
        raise ArithmeticError("terminal probability mass changed")
    sign = 1 if hero == 0 else -1
    forward = sign * math.fsum(
        reach[i] * state.payoff for i, state in enumerate(tree.states) if state.terminal
    )
    backward = sign * values[0]
    if abs(forward - backward) > VALUE_TOLERANCE_CHIPS:
        raise ArithmeticError("forward/backward root return mismatch")
    return backward, mass


def classify(paired_pots: Mapping[str, Mapping[str, float]]) -> str:
    """Apply only the published twelve-cell return thresholds."""
    if set(paired_pots) != {
        "high_dry_oop_a",
        "high_wet_ip_a",
        "high_dry_oop_b",
        "high_wet_ip_b",
    } or any(set(cells) != set(STYLES) for cells in paired_pots.values()):
        raise ValueError("complete fixed 12-cell grid required")
    values = [paired_pots[game][style] for game in paired_pots for style in STYLES]
    if any(not math.isfinite(value) for value in values):
        raise ValueError("nonfinite return")
    means = [math.fsum(cells.values()) / 3 for cells in paired_pots.values()]
    mean = math.fsum(values) / 12
    if any(value < -0.01 for value in values) or mean <= -0.01:
        return "return_negative"
    if (
        all(value >= -0.01 for value in values)
        and all(value >= 0 for value in means)
        and mean >= 0.01
    ):
        return "return_positive"
    return "inconclusive"
