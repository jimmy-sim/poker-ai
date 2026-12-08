"""Reconcile eight independent children with every published own return cell."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from medium_dcfr_new_cohort.gate import (
    RETURNS,
    require_native_admission,
    source_fingerprint,
)
from medium_dcfr_new_cohort.native_audit import write_once
from medium_dcfr_new_cohort.plan import GAMES, MAX_RSS, paths
from medium_dcfr_new_cohort.returns import STYLES

TOLERANCE_CHIPS = 1e-9
POT_CHIPS = 36


def reconcile(arms: list[dict[str, Any]], published: dict[str, Any]) -> dict[str, Any]:
    """Check all roots and the fixed twelve-cell equal-weight arithmetic."""
    if len(arms) != 8 or len(published.get("cells", [])) != 12:
        raise ArithmeticError("complete eight-arm/twelve-cell audit required")
    cells: list[dict[str, Any]] = []
    for game_index, game in enumerate(GAMES):
        signed, candidate = arms[2 * game_index : 2 * game_index + 2]
        for arm_offset, arm in enumerate((signed, candidate)):
            if (
                arm.get("status") != "completed"
                or arm.get("index") != 2 * game_index + arm_offset
                or arm.get("game") != game
                or arm.get("arm") != paths()[2 * game_index + arm_offset].arm
                or arm.get("seconds", 90) >= 90
                or arm.get("peak_rss_bytes", MAX_RSS) >= MAX_RSS
                or len(arm.get("rows", [])) != 3
                or arm.get("initial_pot_chips") != POT_CHIPS
                or not arm.get("child_identity", {}).get("source_import")
            ):
                raise ArithmeticError("missing, misordered or uncapped audit arm")
        for style_index, style in enumerate(STYLES):
            own = published["cells"][3 * game_index + style_index]
            srow = signed["rows"][style_index]
            drow = candidate["rows"][style_index]
            if (
                any(
                    row.get("opponent") != style or row.get("game") != game
                    for row in (srow, drow)
                )
                or own["opponent"] != style
                or own["game"] != game
            ):
                raise ArithmeticError("audited game/opponent order changed")
            s, d = srow["forward_chips"], drow["forward_chips"]
            if any(
                not math.isfinite(v)
                for v in (s, d, own["signed_chips"], own["candidate_chips"])
            ):
                raise ArithmeticError("nonfinite audited return")
            if (
                abs(s - own["signed_chips"]) > TOLERANCE_CHIPS
                or abs(d - own["candidate_chips"]) > TOLERANCE_CHIPS
                or srow["native_max_error_chips"] >= TOLERANCE_CHIPS
                or drow["native_max_error_chips"] >= TOLERANCE_CHIPS
            ):
                raise ArithmeticError("independent root or scalar mismatch")
            difference = d - s
            if (
                abs(difference - own["difference_chips"]) > TOLERANCE_CHIPS
                or abs(difference / POT_CHIPS - own["difference_pots"])
                > TOLERANCE_CHIPS / POT_CHIPS
            ):
                raise ArithmeticError("paired difference changed")
            cells.append(
                {
                    "game": game,
                    "opponent": style,
                    "signed_chips": s,
                    "candidate_chips": d,
                    "difference_chips": difference,
                    "difference_pots": difference / POT_CHIPS,
                }
            )
    mean = math.fsum(row["difference_pots"] for row in cells) / 12
    if (
        abs(mean - published["equal_weight_mean_difference_pots"])
        > TOLERANCE_CHIPS / POT_CHIPS
    ):
        raise ArithmeticError("fixed equal-weight mean changed")
    return {
        "status": "independently_corroborated",
        "own_classification": published["status"],
        "cells": cells,
        "equal_weight_mean_difference_pots": mean,
        "reference_comparison_only": True,
    }


def assemble(root: Path, output: Path, *, wall_seconds: float, peak_rss: int) -> None:
    """Seal a full audit or retain its reconciliation failure."""
    fingerprint = source_fingerprint(root)
    require_native_admission(root, fingerprint)
    if wall_seconds >= 900 or peak_rss >= MAX_RSS:
        raise ArithmeticError("whole audit time or parent RSS cap reached")
    arms: list[dict[str, Any]] = []
    for index in range(8):
        path = output / f"arm{index:02d}" / "result.json"
        if not path.is_file():
            raise ArithmeticError("missing audited arm result")
        arm: dict[str, Any] = json.loads(path.read_bytes())
        if arm.get("source_fingerprint") != fingerprint:
            raise ArithmeticError("audited arm source changed")
        arms.append(arm)
    published: dict[str, Any] = json.loads(
        (root / RETURNS / "classification.json").read_bytes()
    )
    try:
        result = reconcile(arms, published)
        result.update(
            source_fingerprint=fingerprint,
            whole_wall_seconds=wall_seconds,
            parent_peak_rss_bytes=peak_rss,
        )
        write_once(output / "result.json", result)
    except BaseException as error:
        write_once(
            output / "failure.json",
            {
                "status": "failed_retained",
                "complete_arm_count": len(arms),
                "failure": {"type": type(error).__name__, "reason": str(error)},
            },
        )
        raise
