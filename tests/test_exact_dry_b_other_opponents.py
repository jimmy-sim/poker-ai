"""Analytic passive/pressure returns and source/authentication guards."""

import importlib.util
import json
import sys
import time
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any, cast

import pytest

from poker_ai.engine import Action, ActionKind
from poker_ai.postflop.game import Spot
from poker_ai.postflop.tree import SpotTree

ROOT = Path(__file__).resolve().parents[1]


def _module(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, ROOT / f"scripts/{name}.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


exact = _module("exact_dry_b_other_opponents")
audit = _module("audit_exact_dry_b_other_opponents")
full = sys.modules["exact_dry_b_full_uniform"]


class _Dealer:
    def observe(self, seat: int) -> SimpleNamespace:
        return SimpleNamespace(
            seat=seat,
            hole_cards=(0, 1) if seat == 1 else (6, 7),
            board=(2, 3, 4, 5),
            pot=4,
            legal_actions=SimpleNamespace(call_amount=2),
        )


def _state(actor: int, *, payoff: int | None = None) -> Any:
    return SimpleNamespace(
        chance=False,
        terminal=payoff is not None,
        actor=actor,
        actions=(0, 1),
        dealer=_Dealer(),
        payoff=payoff or 0,
    )


def _toy() -> SpotTree:
    """Passive chooses check (+10 delta); pressure raises (+2 delta)."""
    return SpotTree(
        spot=cast(
            Spot,
            SimpleNamespace(name="toy", rules=SimpleNamespace(action_abstraction=None)),
        ),
        states=(
            _state(0),
            _state(1),
            _state(1),
            _state(1, payoff=0),
            _state(1, payoff=-10),
            _state(1, payoff=-3),
            _state(1, payoff=-5),
        ),
        children=((1, 2), (3, 4), (5, 6), (), (), (), ()),
        information=(0, 1, 2, -1, -1, -1, -1),
        representatives=(0, 1, 2),
        keys=("opponent", "check", "raise"),
        owners=(0, 1, 1),
        menus=((0, 1), (0, 1), (0, 1)),
        chance_probabilities=((), (), (), (), (), (), ()),
        payoffs=(0, 0, 0, 0, -10, -3, -5),
    )


def _menu(observation: SimpleNamespace, _: Any) -> tuple[tuple[int, Action], ...]:
    if observation.seat == 0:
        return (
            (0, Action(ActionKind.CHECK)),
            (1, Action(ActionKind.RAISE_TO, 20)),
        )
    return ((0, Action(ActionKind.FOLD)), (1, Action(ActionKind.CALL)))


@pytest.mark.parametrize("style,expected", [("passive", 10), ("pressure", 2)])
def test_analytic_opponent_returns_and_attribution(
    monkeypatch: pytest.MonkeyPatch, style: str, expected: int
) -> None:
    monkeypatch.setattr(exact, "observation_actions", _menu)
    monkeypatch.setattr(audit, "observation_actions", _menu)
    monkeypatch.setattr(full, "observation_actions", _menu)
    monkeypatch.setattr(audit, "root_return", lambda state: -state.payoff)
    tree = _toy()
    candidate_rows = {
        "opponent": ((0, 1), (0.5, 0.5)),
        "check": ((0, 1), (0.0, 1.0)),
        "raise": ((0, 1), (0.0, 1.0)),
    }
    signed_rows = {
        "opponent": ((0, 1), (0.5, 0.5)),
        "check": ((0, 1), (1.0, 0.0)),
        "raise": ((0, 1), (1.0, 0.0)),
    }
    candidate = exact.full_policy(tree, candidate_rows, style)
    signed = exact.full_policy(tree, signed_rows, style)
    result = exact.decompose(tree, candidate, signed, require_pr161=False)
    assert result["difference_chips"] == expected
    assert result["component_sum_chips"] == expected
    assert result["terminal_mass_candidate"] == 1
    rows = {row["key"]: row for row in result["rows"]}
    assert rows["check" if style == "pressure" else "raise"]["reach"] == 0
    from saved_policy_capability.spot import SavedSpotPolicy

    candidate_saved = SavedSpotPolicy(
        spot=tree.spot, rows=candidate_rows, policy_sha256="candidate"
    )
    signed_saved = SavedSpotPolicy(
        spot=tree.spot, rows=signed_rows, policy_sha256="signed"
    )
    result.update(
        {
            "schema": "dry-b-other-opponents-v1",
            "opponent": style,
            "game": tree.spot.name,
            "candidate_policy_sha256": "candidate",
            "signed_policy_sha256": "signed",
        }
    )
    result = json.loads(json.dumps(result))
    checked = audit.audit(
        result, tree, candidate_saved, signed_saved, style, time.monotonic()
    )
    assert checked["difference_chips"] == expected
    assert checked["component_sum_chips"] == expected
    assert checked["rows_checked"] == 2
    result["rows"][0]["component_chips"] += 1
    with pytest.raises(ArithmeticError, match="component"):
        audit.audit(
            result, tree, candidate_saved, signed_saved, style, time.monotonic()
        )


def test_identical_policy_zero_difference(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(exact, "observation_actions", _menu)
    monkeypatch.setattr(full, "observation_actions", _menu)
    tree = _toy()
    rows = {key: ((0, 1), (0.25, 0.75)) for key in tree.keys}
    policy = exact.full_policy(tree, rows, "passive")
    result = exact.decompose(tree, policy, policy, require_pr161=False)
    assert result["difference_chips"] == result["component_sum_chips"] == 0


def test_missing_rows_bad_mass_and_mismatched_observation_menu(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(exact, "observation_actions", _menu)
    tree = _toy()
    rows = {key: ((0, 1), (0.5, 0.5)) for key in tree.keys}
    with pytest.raises(ArithmeticError, match="missing"):
        exact.full_policy(tree, {"check": rows["check"]}, "passive")
    rows["check"] = ((0, 1), (0.6, 0.6))
    with pytest.raises(ValueError, match="invalid spot policy"):
        exact.full_policy(tree, rows, "passive")
    monkeypatch.setattr(
        exact, "observation_actions", lambda *_: ((9, Action(ActionKind.CHECK)),)
    )
    with pytest.raises(ArithmeticError, match="menus differ"):
        exact.opponent_distribution(tree, 0, "passive")


def test_pressure_uses_largest_raise_and_fallback_call(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    tree = _toy()
    tree = SpotTree(
        spot=tree.spot,
        states=tree.states,
        children=tree.children,
        information=tree.information,
        representatives=tree.representatives,
        keys=tree.keys,
        owners=tree.owners,
        menus=((0, 1, 2), (0, 1), (0, 1)),
        chance_probabilities=tree.chance_probabilities,
        payoffs=tree.payoffs,
    )

    def large_menu(
        observation: SimpleNamespace, _: Any
    ) -> tuple[tuple[int, Action], ...]:
        assert observation.seat == 0
        return (
            (0, Action(ActionKind.CHECK)),
            (1, Action(ActionKind.RAISE_TO, 12)),
            (2, Action(ActionKind.RAISE_TO, 20)),
        )

    monkeypatch.setattr(exact, "observation_actions", large_menu)
    assert exact.opponent_distribution(tree, 0, "pressure") == (0.0, 0.0, 1.0)
    assert exact.opponent_distribution(tree, 0, "passive") == (1.0, 0.0, 0.0)

    def call_menu(
        observation: SimpleNamespace, _: Any
    ) -> tuple[tuple[int, Action], ...]:
        assert observation.seat == 0
        return (
            (0, Action(ActionKind.FOLD)),
            (1, Action(ActionKind.CALL)),
            (2, Action(ActionKind.RAISE_TO, 20)),
        )

    monkeypatch.setattr(exact, "observation_actions", call_menu)
    assert exact.opponent_distribution(tree, 0, "passive") == (0.0, 1.0, 0.0)

    def no_raise(
        observation: SimpleNamespace, _: Any
    ) -> tuple[tuple[int, Action], ...]:
        assert observation.seat == 0
        return (
            (0, Action(ActionKind.FOLD)),
            (1, Action(ActionKind.CALL)),
            (2, Action(ActionKind.FOLD)),
        )

    monkeypatch.setattr(exact, "observation_actions", no_raise)
    assert exact.opponent_distribution(tree, 0, "pressure") == (0.0, 1.0, 0.0)


def test_audit_rejects_missing_record(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(exact, "observation_actions", _menu)
    monkeypatch.setattr(full, "observation_actions", _menu)
    tree = _toy()
    rows = {key: ((0, 1), (0.5, 0.5)) for key in tree.keys}
    policy = exact.full_policy(tree, rows, "passive")
    raw = exact.decompose(tree, policy, policy, require_pr161=False)
    raw.update(
        {
            "schema": "dry-b-other-opponents-v1",
            "opponent": "passive",
            "game": "toy",
            "candidate_policy_sha256": "x",
            "signed_policy_sha256": "x",
        }
    )
    raw["rows"].pop()
    from saved_policy_capability.spot import SavedSpotPolicy

    saved = SavedSpotPolicy(spot=tree.spot, rows=rows, policy_sha256="x")
    with pytest.raises(ArithmeticError, match="missing"):
        audit.audit(raw, tree, saved, saved, "passive", time.monotonic())


def test_real_published_archive_loads_both_frozen_opponents() -> None:
    """Authenticate own policies and menus without computing a strength outcome."""
    from saved_policy_capability.spot import (
        ARM,
        CONTROL_ARM,
        _authenticated_tree,
        _read_policy,
    )

    spec, matrix = _authenticated_tree(ROOT, "dry-b")
    candidate = _read_policy(
        ROOT, matrix, spec, spec.candidate_index, ARM, "average", spec.candidate_sha256
    )
    signed = _read_policy(
        ROOT,
        matrix,
        spec,
        spec.control_index,
        CONTROL_ARM,
        "linear_average",
        spec.control_sha256,
    )
    assert candidate.policy_sha256 == spec.candidate_sha256
    assert signed.policy_sha256 == spec.control_sha256
    exact.check_game(matrix.source)
    for style in exact.STYLES:
        candidate_full = exact.full_policy(matrix.source, dict(candidate.rows), style)
        signed_full = exact.full_policy(matrix.source, dict(signed.rows), style)
        assert len(candidate_full) == len(matrix.source.keys)
        assert all(
            candidate_full[i] == signed_full[i]
            for i, owner in enumerate(matrix.source.owners)
            if owner == 0
        )
