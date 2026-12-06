"""Independent audit handles a solvable game and rejects damaged raw rows."""

import copy
import importlib.util
import sys
import time
from pathlib import Path
from types import MappingProxyType, ModuleType, SimpleNamespace
from typing import Any, cast

import pytest

from poker_ai.postflop.game import Spot
from poker_ai.postflop.tree import SpotTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from saved_policy_capability.spot import SavedSpotPolicy  # noqa: E402

SPEC = importlib.util.spec_from_file_location(
    "audit_exact_dry_b_full_uniform", ROOT / "scripts/audit_exact_dry_b_full_uniform.py"
)
assert SPEC is not None and SPEC.loader is not None
audit_module: ModuleType = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = audit_module
SPEC.loader.exec_module(audit_module)


def _state(*, chance: bool = False, terminal: bool = False, payoff: int = 0) -> Any:
    return SimpleNamespace(
        chance=chance,
        terminal=terminal,
        actor=1,
        actions=(0, 1) if not terminal else (),
        chance_probabilities=(0.5, 0.5) if chance else (),
        payoff=payoff,
    )


def _fixture() -> tuple[dict[str, Any], SpotTree, SavedSpotPolicy, SavedSpotPolicy]:
    spot = cast(Spot, SimpleNamespace(name="toy"))
    tree = SpotTree(
        spot=spot,
        states=(
            _state(chance=True),
            _state(),
            _state(terminal=True),
            _state(terminal=True, payoff=-10),
            _state(terminal=True),
        ),
        children=((1, 4), (2, 3), (), (), ()),
        information=(-1, 0, -1, -1, -1),
        representatives=(1,),
        keys=("first",),
        owners=(1,),
        menus=((0, 1),),
        chance_probabilities=((0.5, 0.5), (), (), (), ()),
        payoffs=(0, 0, 0, -10, 0),
    )
    candidate = SavedSpotPolicy(
        spot, MappingProxyType({"first": ((0, 1), (0.0, 1.0))}), "candidate"
    )
    signed = SavedSpotPolicy(
        spot, MappingProxyType({"first": ((0, 1), (1.0, 0.0))}), "signed"
    )
    raw: dict[str, Any] = {
        "schema": "dry-b-full-uniform-v1",
        "game": "toy",
        "candidate_policy_sha256": "candidate",
        "signed_policy_sha256": "signed",
        "candidate_chips": 5,
        "signed_chips": 0,
        "difference_chips": 5,
        "street_components_chips": {"turn": 5, "river": 0},
        "rows": [
            {
                "info": 0,
                "key": "first",
                "reach": 0.5,
                "candidate_probabilities": [0.0, 1.0],
                "signed_probabilities": [1.0, 0.0],
                "conditional_action_values": [0.0, 10.0],
                "component_chips": 5.0,
                "street": "turn",
            }
        ],
    }
    return raw, tree, candidate, signed


def test_independent_toy_root_and_attribution(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(audit_module, "root_return", lambda state: -state.payoff)
    raw, tree, candidate, signed = _fixture()
    result = audit_module.audit(raw, tree, candidate, signed, time.monotonic())
    assert result["candidate_chips"] == 5
    assert result["signed_chips"] == 0
    assert result["component_sum_chips"] == 5
    assert result["candidate_terminal_mass"] == 1


@pytest.mark.parametrize(
    ("change", "match"),
    [
        ("missing", "missing"),
        ("duplicate", "missing|duplicated"),
        ("value", "component"),
        ("reach", "reach"),
        ("probability", "probabilities"),
        ("root", "root"),
        ("schema", "schema"),
    ],
)
def test_rejects_corrupt_published_rows(
    monkeypatch: pytest.MonkeyPatch, change: str, match: str
) -> None:
    monkeypatch.setattr(audit_module, "root_return", lambda state: -state.payoff)
    raw, tree, candidate, signed = _fixture()
    damaged = copy.deepcopy(raw)
    if change == "missing":
        damaged["rows"] = []
    elif change == "duplicate":
        damaged["rows"].append(copy.deepcopy(damaged["rows"][0]))
    elif change == "value":
        damaged["rows"][0]["component_chips"] += 1
    elif change == "reach":
        damaged["rows"][0]["reach"] += 0.1
    elif change == "probability":
        damaged["rows"][0]["candidate_probabilities"][0] = 0.1
    elif change == "root":
        damaged["difference_chips"] += 1
    else:
        damaged["schema"] = "altered"
    with pytest.raises(ArithmeticError, match=match):
        audit_module.audit(damaged, tree, candidate, signed, time.monotonic())
