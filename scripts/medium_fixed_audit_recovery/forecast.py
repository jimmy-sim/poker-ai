"""Conservative, score-blind admission arithmetic for the fixed eight-arm audit."""

from __future__ import annotations

import math
from typing import Any

from medium_fixed_audit_recovery.plan import GAMES, RSS_CAP_BYTES


def strict_bound_seconds(max_load_seconds: float) -> float:
    """Return `2 × (8 × (P + 30)) + 120` seconds, with P in seconds/arm."""
    if not math.isfinite(max_load_seconds) or max_load_seconds <= 0:
        raise ArithmeticError("positive finite score-blind load required")
    return 2 * (8 * (max_load_seconds + 30)) + 120


def decision(profile: dict[str, Any]) -> dict[str, Any]:
    """Admit only all eight fixed, unscored, capped profile arms."""
    rows = profile.get("rows")
    if (
        profile.get("status") != "completed"
        or not profile.get("no_score_or_reference")
        or not isinstance(rows, list)
        or len(rows) != 8
        or profile.get("whole_seconds", 180) >= 180
        or profile.get("parent_peak_rss_bytes", RSS_CAP_BYTES) >= RSS_CAP_BYTES
    ):
        raise ArithmeticError("complete capped score-blind profile missing")
    walls: list[float] = []
    for index, row in enumerate(rows):
        wall = row.get("load_seconds")
        rss = row.get("peak_rss_bytes")
        if (
            row.get("index") != index
            or row.get("game") != GAMES[index // 2]
            or not isinstance(wall, (float, int))
            or not math.isfinite(wall)
            or wall <= 0
            or not isinstance(rss, int)
            or rss >= RSS_CAP_BYTES
            or rss <= 0
        ):
            raise ArithmeticError("uncapped or misordered score-blind profile arm")
        walls.append(float(wall))
    peak = max(walls)
    bound = strict_bound_seconds(peak)
    return {
        "status": "admitted" if bound < 900 else "rejected",
        "max_load_seconds": peak,
        "strict_bound_seconds": bound,
        "whole_cap_seconds": 900,
        "parent_and_child_rss_cap_bytes": RSS_CAP_BYTES,
        "arm_count": 8,
        "calculation_allowance_seconds_per_arm": 30,
        "reserve_seconds": 120,
    }
