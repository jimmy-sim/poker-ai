"""Analytic decision attribution, reach and ranking checks."""

# ruff: noqa: E402

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import pytest

from poker_ai.abstraction.actions import ActionAbstraction
from poker_ai.engine import Action, ActionKind, Observation
from poker_ai.postflop.game import Spot, SpotState
from poker_ai.postflop.tree import SpotTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from high_spr_wet_decisions import core


class _Dealer:
    def observe(self, seat: int) -> Observation:
        assert seat == 1, "diagnosis may only see the acting hero observation"
        return cast(
            Observation,
            SimpleNamespace(
                board=(0, 1, 2, 3),
                hole_cards=(4, 5),
                pot=4,
                stacks=(198, 198),
                legal_actions=SimpleNamespace(call_amount=0),
            ),
        )


def _tree() -> SpotTree:
    dealer = _Dealer()
    states: tuple[Any, ...] = (
        SimpleNamespace(actor=1, terminal=False, chance=False, dealer=dealer),
        SimpleNamespace(actor=1, terminal=True, chance=False, dealer=dealer, payoff=5),
        SimpleNamespace(actor=1, terminal=True, chance=False, dealer=dealer, payoff=-3),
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
        owners=(1,),
        menus=((1, 2),),
        chance_probabilities=((), (), ()),
        payoffs=(0, 5, -3),
    )


def _actions(*_: object) -> tuple[tuple[int, Action], ...]:
    return ((1, Action(ActionKind.CHECK)), (2, Action(ActionKind.RAISE_TO, 12)))


def _tree_with_unreachable() -> SpotTree:
    base = _tree()
    dealer = _Dealer()
    states = cast(
        tuple[SpotState, ...],
        base.states
        + (
            SimpleNamespace(actor=1, terminal=False, chance=False, dealer=dealer),
            SimpleNamespace(
                actor=1, terminal=True, chance=False, dealer=dealer, payoff=7
            ),
            SimpleNamespace(
                actor=1, terminal=True, chance=False, dealer=dealer, payoff=-7
            ),
        ),
    )
    return SpotTree(
        spot=base.spot,
        states=states,
        children=base.children + ((4, 5), (), ()),
        information=base.information + (1, -1, -1),
        representatives=(0, 3),
        keys=("acting-observation", "unreachable-observation"),
        owners=(1, 1),
        menus=((1, 2), (1, 2)),
        chance_probabilities=base.chance_probabilities + ((), (), ()),
        payoffs=base.payoffs + (0, 7, -7),
    )


def test_analytic_seat_one_difference_and_values(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(core, "checked_game", lambda *_: None)
    monkeypatch.setattr(core, "observation_actions", _actions)
    result = core.decompose(
        _tree(),
        ((0.75, 0.25),),
        ((0.25, 0.75),),
        spot_name="high_wet_ip_a",
        expected_candidate_chips=-3,
        expected_signed_chips=1,
    )

    assert result["difference_chips"] == -4
    assert result["component_sum_chips"] == -4
    assert result["street_components_chips"] == {"turn": -4, "river": 0}
    assert result["terminal_mass_candidate"] == result["terminal_mass_signed"] == 1
    row = result["rows"][0]
    assert row["reach"] == 1
    assert row["conditional_action_values_chips"] == [-5, 3]
    assert row["candidate_probabilities"] == (0.75, 0.25)
    assert row["hand"] == ["3c", "3d"]
    assert result["ranking"]["unfavorable_concentration"] == "concentrated"
    assert result["ranking"]["unfavorable_rows_for_80_percent"] == 1


def test_identical_policy_zero_and_corrupt_root_rejected(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(core, "checked_game", lambda *_: None)
    monkeypatch.setattr(core, "observation_actions", _actions)
    policy = ((0.25, 0.75),)
    result = core.decompose(
        _tree(),
        policy,
        policy,
        spot_name="high_wet_ip_b",
        expected_candidate_chips=1,
        expected_signed_chips=1,
    )
    assert result["difference_chips"] == 0
    assert result["ranking"]["unfavorable_concentration"] == "not_applicable"
    with pytest.raises(ArithmeticError, match="frozen root"):
        core.decompose(
            _tree(),
            policy,
            policy,
            spot_name="high_wet_ip_b",
            expected_candidate_chips=1.001,
            expected_signed_chips=1,
        )


def test_unreachable_information_row_has_zero_component(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(core, "checked_game", lambda *_: None)
    monkeypatch.setattr(core, "observation_actions", _actions)
    result = core.decompose(
        _tree_with_unreachable(),
        ((0.75, 0.25), (1.0, 0.0)),
        ((0.25, 0.75), (0.0, 1.0)),
        spot_name="high_wet_ip_a",
        expected_candidate_chips=-3,
        expected_signed_chips=1,
    )
    assert result["reached_rows"] == 1
    assert result["rows"][1]["reach"] == 0
    assert result["rows"][1]["conditional_action_values_chips"] == [None, None]
    assert result["rows"][1]["component_chips"] == 0


def test_reject_wrong_menu_and_outside_spot(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(core, "checked_game", lambda *_: None)
    monkeypatch.setattr(
        core, "observation_actions", lambda *_: ((1, Action(ActionKind.CHECK)),)
    )
    with pytest.raises(ArithmeticError, match="legal action ordering"):
        core.decompose(
            _tree(),
            ((0.5, 0.5),),
            ((0.5, 0.5),),
            spot_name="high_wet_ip_a",
            expected_candidate_chips=-1,
            expected_signed_chips=-1,
        )
    with pytest.raises(ValueError, match="outside fixed"):
        core.decompose(
            _tree(),
            ((0.5, 0.5),),
            ((0.5, 0.5),),
            spot_name="high_dry_oop_a",
            expected_candidate_chips=-1,
            expected_signed_chips=-1,
        )


def test_rank_uses_all_signs_and_index_tiebreak() -> None:
    rows = [
        {"info": 4, "component_chips": -2.0},
        {"info": 2, "component_chips": -2.0},
        {"info": 3, "component_chips": 1.0},
        {"info": 1, "component_chips": 0.0},
    ]
    rank = core.rank_rows(rows)
    assert rank["absolute_top_ten"] == [2, 4, 3]
    assert rank["unfavorable_top_five"] == [2, 4]
    assert rank["favorable_top_five"] == [3]
    assert rank["unfavorable_top_five_share"] == 1
    assert rank["unfavorable_rows_for_80_percent"] == 2
