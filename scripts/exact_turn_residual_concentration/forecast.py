"""Separate conservative admission for one saved-policy diagnostic."""

import json
from decimal import ROUND_DOWN, Decimal
from pathlib import Path
from typing import Any

from river_generalization.gate import require_archive

from exact_turn_residual_concentration.plan import contract

OLD_REPORT = Path("results/known-turn-clipped-transfer/report")
OLD_SOURCE = "97db9310f7f0941111bce2c982fce455b94af3d1413f83703fde958bf9a21af8"


def forecast(root: Path) -> dict[str, Any]:
    """Round the prior full report up, then double and retain save reserve."""
    data = contract(root)
    require_archive(root, root / OLD_REPORT, "report_negative", OLD_SOURCE)
    job = json.loads((root / OLD_REPORT / "job-state.json").read_bytes())
    seconds = Decimal(str(job["observed_wall_seconds"]))
    compute = data["compute"]
    rounded = Decimal(str(compute["prior_upward_rounded_seconds"]))
    expected = Decimal(str(compute["prior_report_whole_seconds"]))
    reserve = Decimal(str(compute["trace_save_reserve_within_cap_seconds"]))
    cap = Decimal(str(compute["trace_cap_seconds"]))
    bound = 2 * rounded + reserve
    if (
        job["status"] != "passed"
        or seconds.quantize(Decimal("0.000001"), rounding=ROUND_DOWN) != expected
        or not seconds <= rounded < seconds + Decimal("0.001")
        or bound != Decimal(str(compute["strict_forecast_seconds"]))
        or reserve != 120
        or cap != 900
    ):
        raise ArithmeticError("pinned prior report clock or bound changed")
    return dict(
        status="admitted" if bound < cap else "rejected",
        prior_report_whole_seconds=float(seconds),
        prior_upward_rounded_seconds=float(rounded),
        strict_bound_seconds=float(bound),
        whole_cap_seconds=int(cap),
        reserve_within_cap_seconds=int(reserve),
        rule="2*197.819+120<900",
    )
