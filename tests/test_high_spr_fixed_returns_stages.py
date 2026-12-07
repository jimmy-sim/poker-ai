"""Fictional proof, conservative admission and full-grid reconciliation."""

import math
import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from high_spr_fixed_returns import stages  # noqa: E402
from high_spr_fixed_returns.proof import fictional_proof  # noqa: E402


def test_fictional_proof_checks_both_hero_signs() -> None:
    assert fictional_proof()["hero_seat_returns"] == [(2.0, 1.0), (-2.0, 1.0)]


def test_admission_is_strict_and_requires_eight_score_blind_children() -> None:
    profile: dict[str, Any] = {
        "status": "completed",
        "children": [
            {"cold_load_seconds": 7.49, "peak_rss_bytes": 500_000_000} for _ in range(8)
        ],
    }
    assert stages.forecast(profile)["status"] == "admitted"
    assert stages.forecast(profile)["conservative_bound_seconds"] == 719.84
    profile["children"][0]["cold_load_seconds"] = 18.75
    assert stages.forecast(profile)["status"] == "rejected"
    profile["children"].pop()
    with pytest.raises(ArithmeticError, match="eight-child"):
        stages.forecast(profile)


def _children() -> list[dict[str, Any]]:
    games = ["high_dry_oop_a", "high_wet_ip_a", "high_dry_oop_b", "high_wet_ip_b"]
    return [
        {
            "path_index": index,
            "spot": games[index // 2],
            "arm": "signed" if index % 2 == 0 else "dcfr",
            "policy_sha256": str(index),
            "cells": {
                style: {
                    "hero_return_chips": 1.0 if index % 2 else 0.0,
                    "terminal_mass": 1.0,
                }
                for style in ("passive", "pressure", "uniform")
            },
        }
        for index in range(8)
    ]


def test_all_twelve_paired_cells_and_independent_audit_reconcile() -> None:
    children = _children()
    own = stages.summarize_own(children)
    assert own["classification"] == "return_positive"
    assert own["equal_12_cell_mean_difference_pots"] == 0.25
    assert len(own["paired_difference_pots"]) == 4
    audit = stages.summarize_audit(own, _children())
    assert audit["maximum_error_chips"] == 0
    changed = _children()
    changed[1]["cells"]["uniform"]["hero_return_chips"] += 2e-9
    with pytest.raises(ArithmeticError, match="24-root tolerance"):
        stages.summarize_audit(own, changed)


def test_incomplete_grid_and_corrupt_mass_rejected() -> None:
    children = _children()
    with pytest.raises(ArithmeticError, match="eight-policy"):
        stages.summarize_own(children[:-1])
    own = stages.summarize_own(children)
    bad = _children()
    bad[0]["cells"]["passive"]["terminal_mass"] = 0.9
    with pytest.raises(ArithmeticError, match="probability mass"):
        stages.summarize_audit(own, bad)
    assert math.isfinite(own["equal_12_cell_mean_difference_pots"])


def test_stage_is_blocked_until_qualified_source_receipt(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def blocked(_: Path) -> None:
        raise FileNotFoundError("exact source receipt absent")

    monkeypatch.setattr(stages, "require_source", blocked)
    with pytest.raises(FileNotFoundError, match="exact source receipt absent"):
        stages.stage_prerequisites(ROOT, "own", "placeholder")
