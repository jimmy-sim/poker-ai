"""Conservative fixed-work gamma-one compute admission from six profiles."""

import math
from typing import Any

from high_spr_dcfr_linear_average.plan import GAMES, MAX_RSS

PROFILE_WORK = 5_000_000
PROFILE_CAP = 600
OWN_CAP = 1_800
AUDIT_CAP = 900


def own_forecast(record: dict[str, Any]) -> dict[str, Any]:
    """Sum each game's slowest three-repeat 80m extrapolation and reserve."""
    if (
        record.get("status") != "completed"
        or record.get("whole_seconds", 0) >= PROFILE_CAP
        or record.get("whole_seconds", 0) <= 0
        or len(record.get("paths", [])) != 6
    ):
        raise ArithmeticError("six complete in-cap gamma-one profiles required")
    maxima: dict[str, float] = {}
    for game in GAMES:
        rows = [row for row in record["paths"] if row.get("game") == game]
        if len(rows) != 3 or {row.get("repeat") for row in rows} != {0, 1, 2}:
            raise ArithmeticError("three fixed repeats per path required")
        estimates: list[float] = []
        for row in rows:
            work = row.get("actual_profile_work")
            seconds = row.get("whole_path_seconds")
            rss = row.get("peak_rss_bytes")
            if (
                type(work) is not int
                or work < PROFILE_WORK
                or type(seconds) not in (float, int)
                or not math.isfinite(seconds)
                or seconds <= 0
                or type(rss) is not int
                or not 0 < rss < MAX_RSS
            ):
                raise ArithmeticError("incomplete gamma-one path profile")
            estimates.append(float(seconds) * 80_000_000 / work)
        maxima[game] = max(estimates)
    t = sum(maxima.values())
    bound = 2 * (t + 120)
    return dict(
        status="admitted" if bound < OWN_CAP else "rejected",
        profile_whole_seconds=record["whole_seconds"],
        per_game_maximum_seconds=maxima,
        T_seconds=t,
        strict_bound_seconds=bound,
        whole_own_cap_seconds=OWN_CAP,
        rule="2*(sum(max_three_scaled_80m_seconds)+120)<1800",
    )


def audit_forecast(prior_seconds: float, cases: int = 8) -> dict[str, Any]:
    """Fixed prior 32-case runtime scaled to eight candidate-only scalars."""
    if cases != 8 or prior_seconds != 124.245165667:
        raise ArithmeticError("frozen reference forecast inputs changed")
    scaled_milliseconds = math.ceil(prior_seconds * cases / 32 * 1000)
    bound = 2 * (scaled_milliseconds / 1000 + 120)
    return dict(
        status="admitted" if bound < AUDIT_CAP else "rejected",
        prior_32_case_seconds=prior_seconds,
        cases=cases,
        strict_bound_seconds=bound,
        whole_audit_cap_seconds=AUDIT_CAP,
        rule="2*(ceil_millis(124.245165667*8/32)+120)<900",
    )
