"""Separate data-only conservative own and reference admissions."""

import json
from decimal import ROUND_DOWN, Decimal
from pathlib import Path
from typing import Any

from river_generalization.gate import require_archive

from known_turn_late_window.plan import contract

PRIOR_REPORT = Path("results/known-turn-clipped-transfer/report")
PRIOR_NATIVE = Path("results/known-turn-clipped-transfer/native")
PRIOR_SOURCE = "97db9310f7f0941111bce2c982fce455b94af3d1413f83703fde958bf9a21af8"


def _bound(
    root: Path, archive: Path, key: str, cap_key: str, reserve_key: str
) -> dict[str, Any]:
    data = contract(root)
    status = "report_negative" if key == "own" else "native_audited"
    require_archive(root, root / archive, status, PRIOR_SOURCE)
    job: dict[str, Any] = json.loads((root / archive / "job-state.json").read_bytes())
    seconds = Decimal(str(job["observed_wall_seconds"]))
    compute = data["compute"]
    prior = Decimal(
        str(compute[f"prior_{'report' if key == 'own' else 'audit'}_clock_seconds"])
    )
    upward = Decimal(
        str(compute[f"prior_{'report' if key == 'own' else 'audit'}_upward_seconds"])
    )
    reserve = Decimal(str(compute[reserve_key]))
    cap = Decimal(str(compute[cap_key]))
    bound = 2 * upward + reserve
    if (
        job["status"] != "passed"
        or seconds.quantize(Decimal("0.000001"), rounding=ROUND_DOWN) != prior
        or not seconds <= upward < seconds + Decimal("0.001")
        or bound != Decimal(str(compute[f"strict_{key}_forecast_seconds"]))
        or reserve != 120
        or cap != 900
    ):
        raise ArithmeticError("pinned prior clock or strict forecast changed")
    return dict(
        status="admitted" if bound < cap else "rejected",
        prior_whole_seconds=float(seconds),
        prior_upward_seconds=float(upward),
        strict_bound_seconds=float(bound),
        whole_cap_seconds=int(cap),
        reserve_within_cap_seconds=int(reserve),
        rule=f"2*{upward}+{reserve}<{cap}",
    )


def own_forecast(root: Path) -> dict[str, Any]:
    """Require the prior full 48-policy/42-row report clock, not a sample."""
    return _bound(
        root, PRIOR_REPORT, "own", "own_cap_seconds", "own_reserve_inside_cap_seconds"
    )


def audit_forecast(root: Path) -> dict[str, Any]:
    """Require the prior complete 24-policy native audit clock."""
    return _bound(
        root,
        PRIOR_NATIVE,
        "audit",
        "audit_cap_seconds",
        "audit_reserve_inside_cap_seconds",
    )
