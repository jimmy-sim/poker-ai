"""Data-only conservative admission from the retained failed-run clock."""

import json
from decimal import ROUND_CEILING, ROUND_DOWN, Decimal
from pathlib import Path
from typing import Any

from river_generalization.gate import require_archive

from known_turn_streaming_preflight.plan import PARENT_FINGERPRINT, contract

FAILURE = Path("results/known-turn-late-window-readout/failure")


def forecast(root: Path) -> dict[str, Any]:
    """Bound four serial children using the failed complete preflight clock."""
    data = contract(root)
    require_archive(root, root / FAILURE, "failed_retained", PARENT_FINGERPRINT)
    job: dict[str, Any] = json.loads((root / FAILURE / "job-state.json").read_bytes())
    seconds = Decimal(str(job["observed_wall_seconds"]))
    compute = data["compute"]
    upward = seconds.quantize(Decimal("0.001"), rounding=ROUND_CEILING)
    prior = Decimal(str(compute["prior_failed_wall_seconds"]))
    bound = 4 * upward + Decimal(str(compute["inside_cap_reserve_seconds"]))
    cap = Decimal(str(compute["whole_cap_seconds"]))
    if (
        job["status"] != "failed"
        or job["stage"] != "own"
        or job["source_fingerprint"] != PARENT_FINGERPRINT
        or seconds.quantize(Decimal("0.000000001"), rounding=ROUND_DOWN) != prior
        or upward != Decimal(str(compute["prior_upward_seconds"]))
        or bound != Decimal(str(compute["strict_forecast_seconds"]))
        or compute["inside_cap_reserve_seconds"] != 120
        or compute["whole_cap_seconds"] != 900
    ):
        raise ArithmeticError("pinned failed clock or serial forecast changed")
    return dict(
        status="admitted" if bound < cap else "rejected",
        prior_failed_wall_seconds=float(seconds),
        prior_upward_seconds=float(upward),
        strict_bound_seconds=float(bound),
        whole_cap_seconds=int(cap),
        reserve_within_cap_seconds=120,
        rule=f"4*{upward}+120<{cap}",
        resource_only=True,
    )
