"""Data-only PR128 prior-clock profile and conservative admission."""

import json
import math
from pathlib import Path
from typing import Any

from known_turn_zero_row_reach_recovery.gate import contract

PARENT_JOB = Path("results/known-turn-zero-mass-anchor/report/job-state.json")


def profile(root: Path) -> dict[str, Any]:
    """Read only the already published full report clock and resource pins."""
    data = contract(root)
    job: dict[str, Any] = json.loads((root / PARENT_JOB).read_bytes())
    expected = data["compute"]["parent_report_clock_seconds"]
    if (
        job["stage"] != "report"
        or job["status"] != "passed"
        or job["source_fingerprint"] != data["parent_source_fingerprint"]
        or job["observed_wall_seconds"] != expected
        or not 0 < expected <= 54.210
    ):
        raise ArithmeticError("pinned prior full-report clock changed")
    return dict(
        status="profile_published",
        parent_report_clock_seconds=expected,
        rounded_clock_seconds=54.210,
        maximum_published_child_rss_bytes=851_214_336,
        new_policy_opened=False,
        changed_row_outcome_collected=False,
    )


def admission(root: Path) -> dict[str, Any]:
    """Charge four full report clocks plus inside-cap failure reserve."""
    data = contract(root)
    prior = profile(root)
    forecast = 4 * prior["rounded_clock_seconds"] + 120
    if (
        not math.isclose(forecast, 336.840, rel_tol=0, abs_tol=1e-9)
        or not math.isclose(
            forecast,
            data["compute"]["forecast_seconds"],
            rel_tol=0,
            abs_tol=1e-9,
        )
        or forecast >= data["compute"]["whole_cap_seconds"]
        or data["compute"]["internal_stop_seconds"] + 120
        != data["compute"]["whole_cap_seconds"]
    ):
        raise ArithmeticError("conservative zero-row reach admission rejected")
    return dict(
        status="admitted",
        forecast_seconds=forecast,
        whole_cap_seconds=900,
        internal_stop_seconds=780,
        inside_cap_reserve_seconds=120,
        child_rss_strict_bytes=1_500_000_000,
        no_real_diagnostic_yet=True,
    )
