"""Observation-only hard switch between authenticated PR137 own saved rows.

The switch reads public stacks and the acting seat's legal observation. It never
uses a hidden opponent card, opponent-style label or future river.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Literal

from saved_policy_capability.spot import observation_actions

from poker_ai.abstraction.actions import ActionAbstraction
from poker_ai.engine import ActionKind, Observation
from poker_ai.postflop.tree import Policy, SpotTree

Rows = Mapping[str, tuple[tuple[int, ...], tuple[float, ...]]]
Style = Literal["passive", "pressure", "uniform"]
STYLES: tuple[Style, ...] = ("passive", "pressure", "uniform")
MASS_TOLERANCE = 1e-10


def allin_switch(
    observation: Observation, menu: tuple[int, ...], abstraction: ActionAbstraction
) -> bool:
    """Select S iff the opponent is publicly all-in and a positive call is owed."""
    if observation.actor != observation.seat or observation.seat not in (0, 1):
        raise ArithmeticError("switch requires an acting heads-up observation")
    if len(observation.stacks) != 2 or any(stack < 0 for stack in observation.stacks):
        raise ArithmeticError("invalid public stack vector")
    concrete = observation_actions(observation, abstraction)
    if tuple(code for code, _ in concrete) != menu:
        raise ArithmeticError("observation differs from supported saved action menu")
    legal = observation.legal_actions
    if legal is None:
        raise ArithmeticError("acting observation has no legal actions")
    if legal.call_amount < 0:
        raise ArithmeticError("negative legal call amount")
    if observation.stacks[1 - observation.seat] != 0 or legal.call_amount == 0:
        return False
    if not legal.can_fold or legal.can_check:
        raise ArithmeticError("inconsistent public all-in call state")
    kinds = {action.kind for _, action in concrete}
    if ActionKind.FOLD not in kinds or ActionKind.CALL not in kinds:
        raise ArithmeticError("all-in defense lacks fold and call")
    return True


def _checked_row(rows: Rows, key: str, menu: tuple[int, ...]) -> tuple[float, ...]:
    saved_menu, probabilities = rows[key]
    if saved_menu != menu:
        raise ArithmeticError("authenticated saved action order changed")
    if any(not math.isfinite(p) or p < 0 for p in probabilities):
        raise ArithmeticError("invalid saved probability")
    if abs(math.fsum(probabilities) - 1) > MASS_TOLERANCE:
        raise ArithmeticError("saved probability row does not normalize")
    return probabilities


def hybrid_policy(
    tree: SpotTree, dcfr: Rows, signed: Rows
) -> tuple[Policy, tuple[bool, ...]]:
    """Take one entire D or S row at each compatible acting information group."""
    if set(dcfr) != set(tree.keys) or set(signed) != set(tree.keys):
        raise ArithmeticError("saved policies have missing or extra information rows")
    policy: list[tuple[float, ...]] = []
    selected: list[bool] = []
    for info, (key, owner, menu) in enumerate(
        zip(tree.keys, tree.owners, tree.menus, strict=True)
    ):
        node = tree.representatives[info]
        state = tree.states[node]
        if state.dealer is None or state.actor != owner:
            raise ArithmeticError("invalid representative acting state")
        observation = state.dealer.observe(owner)
        choose_signed = allin_switch(
            observation, menu, tree.spot.rules.action_abstraction
        )
        d = _checked_row(dcfr, key, menu)
        s = _checked_row(signed, key, menu)
        policy.append(s if choose_signed else d)
        selected.append(choose_signed)
    result = tuple(policy)
    tree.validate_policy(result)
    # A shared information row may represent multiple physical states. Require
    # identical public switch conditions on all of them, not just the exemplar.
    for node, state in enumerate(tree.states):
        if state.terminal or state.chance:
            continue
        info = tree.information[node]
        if info < 0 or state.dealer is None or state.actor is None:
            raise ArithmeticError("decision lacks a valid information row")
        observed = state.dealer.observe(state.actor)
        if (
            allin_switch(observed, tree.menus[info], tree.spot.rules.action_abstraction)
            != selected[info]
        ):
            raise ArithmeticError("one information row crosses all-in switch states")
    return result, tuple(selected)
