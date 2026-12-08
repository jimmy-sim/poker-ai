"""Reconcile eight independent arms to every published paired poker result."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from medium_fixed_audit_recovery.audit import write_once
from medium_fixed_audit_recovery.gate import require_admission
from medium_fixed_audit_recovery.plan import (
    ARM_CAP_SECONDS,
    ARMS,
    GAMES,
    INPUT,
    POT_CHIPS,
    RSS_CAP_BYTES,
    STYLES,
    TOLERANCE_CHIPS,
)


def reconcile(arms: list[dict[str, Any]], published: dict[str, Any]) -> dict[str, Any]:
    """Check all 24 roots/eight scalars and the fixed equal-weight mean.

    Each arm's root is seat-1 net chips. D-S uses the same game, opponent and
    original weighted start. This cross-arm arithmetic is independent of the
    old own result's D-reach/S-continuation decision attribution.
    """
    if len(arms) != 8 or len(published.get("cells", [])) != 12:
        raise ArithmeticError("complete eight-arm/twelve-cell audit required")
    if published.get("initial_pot_chips") != POT_CHIPS:
        raise ArithmeticError("published payoff units changed")
    cells: list[dict[str, Any]] = []
    for game_index, game in enumerate(GAMES):
        signed = arms[2 * game_index]
        candidate = arms[2 * game_index + 1]
        for arm_index, arm in ((0, signed), (1, candidate)):
            if (
                arm.get("status") != "completed"
                or arm.get("index") != 2 * game_index + arm_index
                or arm.get("game") != game
                or arm.get("arm") != ARMS[arm_index]
                or arm.get("seconds", ARM_CAP_SECONDS) >= ARM_CAP_SECONDS
                or arm.get("peak_rss_bytes", RSS_CAP_BYTES) >= RSS_CAP_BYTES
                or len(arm.get("rows", [])) != 3
            ):
                raise ArithmeticError("missing, misordered or uncapped audit arm")
        for style_index, style in enumerate(STYLES):
            old = published["cells"][3 * game_index + style_index]
            signed_row = signed["rows"][style_index]
            candidate_row = candidate["rows"][style_index]
            if (
                old["game"] != game
                or old["opponent"] != style
                or signed_row["opponent"] != style
                or candidate_row["opponent"] != style
            ):
                raise ArithmeticError("audited game/opponent order changed")
            s = signed_row["forward_chips"]
            d = candidate_row["forward_chips"]
            if any(
                not math.isfinite(value)
                for value in (s, d, old["signed_chips"], old["candidate_chips"])
            ):
                raise ArithmeticError("nonfinite audited return")
            if (
                abs(s - old["signed_chips"]) > TOLERANCE_CHIPS
                or abs(d - old["candidate_chips"]) > TOLERANCE_CHIPS
                or signed_row["native_max_error_chips"] >= TOLERANCE_CHIPS
                or candidate_row["native_max_error_chips"] >= TOLERANCE_CHIPS
            ):
                raise ArithmeticError("independent root or scalar mismatch")
            difference = d - s
            if (
                abs(difference - old["difference_chips"]) > TOLERANCE_CHIPS
                or abs(difference / POT_CHIPS - old["difference_initial_pots"])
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
                    "difference_initial_pots": difference / POT_CHIPS,
                }
            )
    mean = math.fsum(row["difference_initial_pots"] for row in cells) / 12
    if abs(mean - published["equal_weight_mean_difference_pots"]) > (
        TOLERANCE_CHIPS / POT_CHIPS
    ):
        raise ArithmeticError("fixed equal-weight mean changed")
    return {
        "status": "independently_corroborated",
        "original_pr171_status": "inconclusive_final_audit_unchanged",
        "cells": cells,
        "equal_weight_mean_difference_pots": mean,
        "reference_comparison_only": True,
    }


def assemble(root: Path, output: Path, *, wall_seconds: float, peak_rss: int) -> None:
    """Seal one complete audit or retain a reconciliation failure."""
    fingerprint = require_admission(root)
    if wall_seconds >= 900 or peak_rss >= RSS_CAP_BYTES:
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
        (
            root / INPUT / "results/medium-fixed-opponent-transfer/returns/summary.json"
        ).read_bytes()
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
