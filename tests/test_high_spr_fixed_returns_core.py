"""Analytic fixed-opponent, seat-sign and frozen-grid checks."""

# ruff: noqa: E402

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import pytest

from poker_ai.abstraction.actions import ActionAbstraction
from poker_ai.engine import Action, ActionKind, Observation
from poker_ai.postflop.game import Spot
from poker_ai.postflop.tree import SpotTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from high_spr_fixed_returns import core, worker


class _Dealer:
    def __init__(self, actor: int) -> None:
        self.actor = actor

    def observe(self, seat: int) -> Observation:
        assert seat == self.actor
        return cast(
            Observation,
            SimpleNamespace(
                seat=seat, actor=seat, terminal=False, legal_actions=object()
            ),
        )


def _toy(actor: int) -> SpotTree:
    dealer = _Dealer(actor)
    states: tuple[Any, ...] = (
        SimpleNamespace(actor=actor, terminal=False, chance=False, dealer=dealer),
        SimpleNamespace(
            actor=actor, terminal=True, chance=False, dealer=dealer, payoff=5
        ),
        SimpleNamespace(
            actor=actor, terminal=True, chance=False, dealer=dealer, payoff=-3
        ),
    )
    return SpotTree(
        spot=cast(
            Spot,
            SimpleNamespace(
                rules=SimpleNamespace(action_abstraction=ActionAbstraction())
            ),
        ),
        states=states,
        children=((1, 2), (), ()),
        information=(0, -1, -1),
        representatives=(0,),
        keys=("acting-observation",),
        owners=(actor,),
        menus=((1, 2),),
        chance_probabilities=((), (), ()),
        payoffs=(0, 5, -3),
    )


def _actions(
    _: Observation, _abstraction: ActionAbstraction
) -> tuple[tuple[int, Action], ...]:
    return (
        (1, Action(ActionKind.CHECK)),
        (2, Action(ActionKind.RAISE_TO, 12)),
    )


@pytest.mark.parametrize("hero,actor,expected", [(0, 0, 3.0), (1, 1, -3.0)])
def test_analytic_saved_return_and_identical_policy(
    monkeypatch: pytest.MonkeyPatch, hero: int, actor: int, expected: float
) -> None:
    monkeypatch.setattr(core, "observation_actions", _actions)
    tree = _toy(actor)
    saved = ((0.75, 0.25),)
    applied = core.fixed_policy(tree, saved, hero, "passive")
    assert applied == saved
    value, mass = core.exact_hero_return(tree, applied, hero)
    assert (value, mass) == (expected, 1.0)
    assert worker.forward_root(tree, applied, hero) == (expected, 1.0)
    assert value - core.exact_hero_return(tree, applied, hero)[0] == 0


@pytest.mark.parametrize(
    "hero,actor,style,expected_row,expected_value",
    [
        (1, 0, "passive", (1.0, 0.0), -5.0),
        (1, 0, "pressure", (0.0, 1.0), 3.0),
        (1, 0, "uniform", (0.5, 0.5), -1.0),
        (0, 1, "passive", (1.0, 0.0), 5.0),
        (0, 1, "pressure", (0.0, 1.0), -3.0),
        (0, 1, "uniform", (0.5, 0.5), 1.0),
    ],
)
def test_opponent_uses_only_own_observation_for_either_seat(
    monkeypatch: pytest.MonkeyPatch,
    hero: int,
    actor: int,
    style: core.Style,
    expected_row: tuple[float, float],
    expected_value: float,
) -> None:
    monkeypatch.setattr(core, "observation_actions", _actions)
    tree = _toy(actor)
    policy = core.fixed_policy(tree, ((0.25, 0.75),), hero, style)
    assert policy == (expected_row,)
    value, mass = core.exact_hero_return(tree, policy, hero)
    assert (value, mass) == (expected_value, 1.0)


def test_reject_mismatched_menu_and_corrupt_policy(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    tree = _toy(1)
    monkeypatch.setattr(
        core, "observation_actions", lambda *_: ((1, Action(ActionKind.CHECK)),)
    )
    with pytest.raises(ArithmeticError, match="menu mismatch"):
        core.fixed_policy(tree, ((0.5, 0.5),), 0, "passive")
    with pytest.raises(ValueError, match="invalid spot policy"):
        core.fixed_policy(tree, ((0.5, float("nan")),), 0, "uniform")


def test_frozen_classification_uses_every_cell() -> None:
    games: dict[str, dict[str, float]] = {
        name: {style: 0.02 for style in core.STYLES}
        for name in (
            "high_dry_oop_a",
            "high_wet_ip_a",
            "high_dry_oop_b",
            "high_wet_ip_b",
        )
    }
    assert core.classify(games) == "return_positive"
    games["high_dry_oop_a"]["uniform"] = -0.011
    assert core.classify(games) == "return_negative"
    games["high_dry_oop_a"]["uniform"] = -0.01
    assert core.classify(games) == "return_positive"
    games["high_dry_oop_a"]["uniform"] = 0.0
    games["high_wet_ip_b"]["passive"] = -0.005
    assert core.classify(games) == "return_positive"
    games = {
        name: {style: 0.0 for style in core.STYLES}
        for name in (
            "high_dry_oop_a",
            "high_wet_ip_a",
            "high_dry_oop_b",
            "high_wet_ip_b",
        )
    }
    assert core.classify(games) == "inconclusive"
    del games["high_wet_ip_b"]["uniform"]
    with pytest.raises(ValueError, match="complete fixed 12-cell"):
        core.classify(games)


def test_weighted_card_mass_blocking_and_terminal_ledger() -> None:
    spot = SimpleNamespace(
        name="high_dry_oop_a",
        pot=4,
        stacks=(198, 198),
        worlds=44,
        board=(0, 1, 2, 3),
        joint=((0, 0, 1.0),),
        ranges=((SimpleNamespace(cards=(4, 5)),), (SimpleNamespace(cards=(6, 7)),)),
    )
    state = SimpleNamespace(
        chance=False,
        terminal=True,
        payoff=3,
        dealer=SimpleNamespace(net_payoffs=(3, -3)),
    )
    tree = cast(SpotTree, SimpleNamespace(spot=spot, states=(state,)))
    core.checked_game(tree, "high_dry_oop_a", 0)
    spot.joint = ((0, 0, 0.9),)
    with pytest.raises(ArithmeticError, match="geometry"):
        core.checked_game(tree, "high_dry_oop_a", 0)
    spot.joint = ((0, 0, 1.0),)
    spot.ranges = ((SimpleNamespace(cards=(4, 5)),), (SimpleNamespace(cards=(3, 7)),))
    with pytest.raises(ArithmeticError, match="blocked cards"):
        core.checked_game(tree, "high_dry_oop_a", 0)
    spot.ranges = ((SimpleNamespace(cards=(4, 5)),), (SimpleNamespace(cards=(6, 7)),))
    state.dealer.net_payoffs = (3, -2)
    with pytest.raises(ArithmeticError, match="zero sum"):
        core.checked_game(tree, "high_dry_oop_a", 0)
