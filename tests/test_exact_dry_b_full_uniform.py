"""Small exact games and guard tests for the whole-policy value identity."""

import importlib.util
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any, cast

import pytest

from poker_ai.engine import Action, ActionKind
from poker_ai.postflop.game import Spot
from poker_ai.postflop.tree import SpotTree

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "exact_dry_b_full_uniform", ROOT / "scripts/exact_dry_b_full_uniform.py"
)
assert SPEC is not None and SPEC.loader is not None
full: ModuleType = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = full
SPEC.loader.exec_module(full)


class _Dealer:
    def observe(self, seat: int) -> SimpleNamespace:
        assert seat == 1
        return SimpleNamespace(
            hole_cards=(0, 1),
            board=(2, 3, 4, 5),
            pot=4,
            legal_actions=SimpleNamespace(call_amount=2),
        )


def _state(*, chance: bool = False, terminal: bool = False, payoff: int = 0) -> Any:
    return SimpleNamespace(
        chance=chance,
        terminal=terminal,
        actor=1,
        dealer=None if chance or terminal else _Dealer(),
        payoff=payoff,
    )


def _toy() -> SpotTree:
    """Half the mass reaches a +10 candidate action; another row is unreachable."""
    return SpotTree(
        spot=cast(
            Spot, SimpleNamespace(rules=SimpleNamespace(action_abstraction=None))
        ),
        states=(
            _state(chance=True),
            _state(),
            _state(terminal=True),
            _state(terminal=True, payoff=-10),
            _state(terminal=True),
            _state(),
            _state(terminal=True, payoff=-100),
            _state(terminal=True, payoff=-200),
        ),
        children=((1, 4, 5), (2, 3), (), (), (), (6, 7), (), ()),
        information=(-1, 0, -1, -1, -1, 1, -1, -1),
        representatives=(1, 5),
        keys=("first", "unreachable"),
        owners=(1, 1),
        menus=((0, 1), (0, 1)),
        chance_probabilities=((0.5, 0.5, 0.0), (), (), (), (), (), (), ()),
        payoffs=(0, 0, 0, -10, 0, 0, -100, -200),
    )


def _menu(*_: Any) -> tuple[tuple[int, Action], ...]:
    return ((0, Action(ActionKind.FOLD)), (1, Action(ActionKind.CALL)))


def test_exact_toy_attribution_and_unreachable_row(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(full, "observation_actions", _menu)
    tree = _toy()
    candidate = ((0.0, 1.0), (0.0, 1.0))
    signed = ((1.0, 0.0), (1.0, 0.0))
    result = full.decompose(tree, candidate, signed, require_pr161=False)
    assert result["candidate_chips"] == 5
    assert result["signed_chips"] == 0
    assert result["difference_chips"] == result["component_sum_chips"] == 5
    assert result["forward_candidate_chips"] == 5
    assert result["terminal_mass_candidate"] == 1
    assert result["rows"][0]["reach"] == 0.5
    assert result["rows"][0]["conditional_action_values"] == [0, 10]
    assert result["rows"][1]["reach"] == 0
    assert result["rows"][1]["component_chips"] == 0
    assert result["rows"][1]["conditional_action_values"] == [None, None]


def test_identical_policy_has_zero_difference(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(full, "observation_actions", _menu)
    policy = ((0.25, 0.75), (0.5, 0.5))
    result = full.decompose(_toy(), policy, policy, require_pr161=False)
    assert result["difference_chips"] == 0
    assert result["component_sum_chips"] == 0
    assert all(row["component_chips"] == 0 for row in result["rows"])


def test_corrupt_or_missing_rows_fail(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(full, "observation_actions", _menu)
    tree = _toy()
    with pytest.raises(ArithmeticError, match="missing"):
        full.full_policy(tree, {"first": ((0, 1), (0.5, 0.5))})
    with pytest.raises(ArithmeticError, match="ordering"):
        full.full_policy(
            tree,
            {key: ((1, 0), (0.5, 0.5)) for key in tree.keys},
        )
    with pytest.raises(ValueError, match="invalid spot policy"):
        full.decompose(
            tree,
            ((-0.1, 1.1), (0.5, 0.5)),
            ((0.5, 0.5), (0.5, 0.5)),
            require_pr161=False,
        )


def test_real_dry_b_joint_removes_blocked_cards() -> None:
    """No policy outcome is calculated by this structural input check."""
    from poker_ai.postflop.game import load_spot

    path = (
        ROOT
        / "configs/known-turn-collision-medium-transfer-spots"
        / "collision_medium_dry_oop_b.json"
    )
    spot = load_spot(path)
    assert spot.worlds == len(spot.joint) * 44
    assert abs(sum(weight for _, _, weight in spot.joint) - 1) < 1e-10
    for first, second, _ in spot.joint:
        cards = spot.board + spot.ranges[0][first].cards + spot.ranges[1][second].cards
        assert len(cards) == len(set(cards)) == 8
