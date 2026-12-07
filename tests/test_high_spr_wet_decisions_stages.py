"""Prospective admission, source gate and independent row arithmetic tests."""

# ruff: noqa: E402

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from high_spr_wet_decisions import plan, stages
from high_spr_wet_decisions.core import rank_rows


def test_fictional_proof_and_strict_four_policy_forecast() -> None:
    assert stages.fictional_proof()["component_chips"] == -4
    profile: dict[str, Any] = {
        "status": "completed",
        "children": [
            {"cold_load_seconds": 7.0, "peak_rss_bytes": 200_000_000} for _ in range(4)
        ],
    }
    assert stages.forecast(profile)["conservative_bound_seconds"] == 536
    assert stages.forecast(profile)["status"] == "admitted"
    profile["children"][0]["cold_load_seconds"] = 70.0
    assert stages.forecast(profile)["status"] == "rejected"
    profile["children"].pop()
    with pytest.raises(ArithmeticError, match="four-policy"):
        stages.forecast(profile)


def test_real_policy_stage_blocked_until_new_source_receipt(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def blocked(_: Path) -> None:
        raise FileNotFoundError("new exact-source receipt absent")

    monkeypatch.setattr(stages, "require_source", blocked)
    with pytest.raises(FileNotFoundError, match="new exact-source receipt absent"):
        stages.prerequisites(ROOT, "profile", "placeholder")


def test_missing_source_pin_rejected_before_policy_load(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for relative in (plan.PROTOCOL, plan.CONFIG):
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes((ROOT / relative).read_bytes())
    monkeypatch.setattr(
        subprocess,
        "check_output",
        lambda args, **_: (tmp_path / str(args[-1]).split(":", 1)[1]).read_bytes(),
    )
    with pytest.raises(FileNotFoundError):
        plan.contract(tmp_path)


def _cell() -> dict[str, Any]:
    rows: list[dict[str, Any]] = [
        {
            "info": 0,
            "street": "turn",
            "reach": 1.0,
            "candidate_probabilities": [0.75, 0.25],
            "signed_probabilities": [0.25, 0.75],
            "conditional_action_values_chips": [-5.0, 3.0],
            "component_chips": -4.0,
        }
    ]
    return {
        "rows": rows,
        "ranking": rank_rows(rows),
        "difference_chips": -4.0,
    }


def _prior() -> dict[str, Any]:
    children: list[dict[str, Any]] = [{} for _ in range(8)]
    for signed, candidate in ((2, 3), (6, 7)):
        children[signed] = {
            "cells": {style: {"hero_return_chips": 1.0} for style in plan.STYLES}
        }
        children[candidate] = {
            "cells": {style: {"hero_return_chips": -3.0} for style in plan.STYLES}
        }
    return {"children": children}


def test_six_cell_row_arithmetic_and_corruption_rejection(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(stages, "_prior", lambda _: _prior())
    output = tmp_path / plan.BASE / "own"
    output.mkdir(parents=True)
    for index, spot in enumerate(plan.SPOTS):
        record = {
            "status": "completed",
            "spot": spot,
            "signed_path_index": (2, 6)[index],
            "candidate_path_index": (3, 7)[index],
            "cells": {style: _cell() for style in plan.STYLES},
        }
        (output / f"path{index:02}.json").write_text(json.dumps(record))
    assert len(stages.audit_rows(tmp_path)["cells"]) == 6
    bad = json.loads((output / "path00.json").read_text())
    bad["cells"]["uniform"]["rows"][0]["component_chips"] = -3.0
    (output / "path00.json").write_text(json.dumps(bad))
    with pytest.raises(ArithmeticError, match="stored decision component"):
        stages.audit_rows(tmp_path)
