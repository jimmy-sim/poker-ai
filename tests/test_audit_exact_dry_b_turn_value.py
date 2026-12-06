"""Independent raw-world audit rejects missing, blocked and altered records."""

import copy
import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "exact_dry_b_audit", ROOT / "scripts/audit_exact_dry_b_turn_value.py"
)
assert SPEC is not None and SPEC.loader is not None
A: ModuleType = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = A
SPEC.loader.exec_module(A)


@pytest.fixture(scope="module")
def published() -> tuple[dict[str, Any], dict[str, Any]]:
    return json.loads((ROOT / A.RAW).read_bytes()), json.loads(
        (ROOT / A.CONFIG).read_bytes()
    )


def test_independent_raw_audit_agrees(
    published: tuple[dict[str, Any], dict[str, Any]],
) -> None:
    raw, config = published
    result = A.audit(raw, config)
    assert result["status"] == "independent_220_world_arithmetic_agrees"
    assert result["worlds"] == 220
    assert result["uniform_equity"] == 0.625
    assert result["uniform_call_chips"] == pytest.approx(50.0, abs=1e-9)


@pytest.mark.parametrize(
    "corruption", ["missing", "duplicate", "blocked", "payout", "posterior"]
)
def test_independent_raw_audit_rejects_corruption(
    published: tuple[dict[str, Any], dict[str, Any]], corruption: str
) -> None:
    raw, config = copy.deepcopy(published)
    worlds = raw["raw_worlds"]
    if corruption == "missing":
        worlds.pop()
    elif corruption == "duplicate":
        worlds[1] = worlds[0]
    elif corruption == "blocked":
        worlds[0]["river"] = "5d"
    elif corruption == "payout":
        worlds[0]["call_chips"] = 199
    else:
        raw["models"]["uniform"]["opponent_hand_posterior"][0]["probability"] += 0.1
    with pytest.raises(ArithmeticError):
        A.audit(raw, config)
