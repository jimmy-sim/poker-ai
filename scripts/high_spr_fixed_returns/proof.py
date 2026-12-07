"""Fictional two-action chip ledger, with no real poker policy or cards."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any, cast

from high_spr_fixed_returns.core import exact_hero_return
from high_spr_fixed_returns.worker import forward_root
from poker_ai.postflop.game import Spot
from poker_ai.postflop.tree import SpotTree


def fictional_proof() -> dict[str, Any]:
    """Independently verify ±2 fictional chips and exact terminal mass."""
    states: tuple[Any, ...] = (
        SimpleNamespace(terminal=False, chance=False),
        SimpleNamespace(terminal=True, chance=False, payoff=6),
        SimpleNamespace(terminal=True, chance=False, payoff=-2),
    )
    tree = SpotTree(
        spot=cast(Spot, SimpleNamespace(name="FICTIONAL_TWO_ACTIONS")),
        states=states,
        children=((1, 2), (), ()),
        information=(0, -1, -1),
        representatives=(0,),
        keys=("fictional",),
        owners=(0,),
        menus=((0, 1),),
        chance_probabilities=((), (), ()),
        payoffs=(0, 6, -2),
    )
    policy = ((0.5, 0.5),)
    values = [exact_hero_return(tree, policy, hero) for hero in (0, 1)]
    ledger = [forward_root(tree, policy, hero) for hero in (0, 1)]
    if values != [(2.0, 1.0), (-2.0, 1.0)] or ledger != values:
        raise ArithmeticError("fictional independent chip ledger failed")
    return {
        "status": "completed",
        "fixture": "fictional two actions",
        "hero_seat_returns": values,
    }
