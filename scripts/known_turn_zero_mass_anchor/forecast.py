"""Conservative admissions from published clocks, without candidate scoring."""

import json
from decimal import ROUND_CEILING, Decimal
from pathlib import Path
from typing import Any

from known_turn_zero_mass_anchor.plan import contract


def _up(value: float) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.001"), rounding=ROUND_CEILING)


def prior_profile(root: Path) -> dict[str, Any]:
    """Read three preexisting launch clocks and no new policy outcome."""
    config = contract(root)["compute"]
    prior_own: dict[str, Any] = json.loads(
        (
            root / "results/known-turn-half-policy-mixture/own/launcher-job-state.json"
        ).read_bytes()
    )
    prior_audit: dict[str, Any] = json.loads(
        (
            root
            / "results/known-turn-half-policy-mixture/native/launcher-job-state.json"
        ).read_bytes()
    )
    preflight: dict[str, Any] = json.loads(
        (root / "results/known-turn-streaming-preflight/own/result.json").read_bytes()
    )
    if (
        prior_own["status"] != "passed"
        or prior_audit["status"] != "passed"
        or preflight["status"] != "completed_unscored"
        or len(preflight["rows"]) != 4
    ):
        raise ArithmeticError("published prior clocks incomplete")
    own = prior_own["observed_wall_seconds"]
    audit = prior_audit["observed_wall_seconds"]
    child = max(row["elapsed_seconds"] for row in preflight["rows"])
    if (
        Decimal(str(own)) != Decimal(str(config["prior_pr118_own_whole_seconds"]))
        or Decimal(str(audit))
        != Decimal(str(config["prior_pr118_audit_whole_seconds"]))
        or Decimal(str(child)) != Decimal(str(config["prior_pr124_max_child_seconds"]))
        or _up(own) != Decimal("99.004")
        or _up(audit) != Decimal("103.162")
        or _up(child) != Decimal("23.728")
    ):
        raise ArithmeticError("pinned prior clock changed")
    return dict(
        status="profile_published",
        data_only=True,
        new_candidate_constructed=False,
        new_policy_scored=False,
        prior_own_seconds=own,
        prior_audit_seconds=audit,
        prior_max_child_seconds=child,
        own_upward_seconds=float(_up(own)),
        audit_upward_seconds=float(_up(audit)),
        child_upward_seconds=float(_up(child)),
    )


def own_forecast(root: Path) -> dict[str, Any]:
    """Stack two four-policy scores, four constructions and in-cap reserve."""
    data = contract(root)["compute"]
    profile = prior_profile(root)
    bound = (
        2 * Decimal(str(profile["own_upward_seconds"]))
        + 4 * Decimal(str(profile["child_upward_seconds"]))
        + Decimal(120)
    )
    cap = Decimal(900)
    if (
        bound != Decimal(str(data["own_forecast_seconds"]))
        or data["own_forecast_rule"] != "2*99.004+4*23.728+120<900"
        or data["own_cap_seconds"] != 900
        or data["reserve_within_cap_seconds"] != 120
    ):
        raise ArithmeticError("fixed fallback own forecast changed")
    return dict(
        status="admitted" if bound < cap else "rejected",
        data_only=True,
        strict_bound_seconds=float(bound),
        whole_cap_seconds=900,
        reserve_within_cap_seconds=120,
        rule=data["own_forecast_rule"],
        inputs=profile,
    )


def audit_forecast(root: Path) -> dict[str, Any]:
    """Double the published four-policy reference clock plus in-cap reserve."""
    data = contract(root)["compute"]
    profile = prior_profile(root)
    bound = 2 * Decimal(str(profile["audit_upward_seconds"])) + Decimal(120)
    cap = Decimal(900)
    if (
        bound != Decimal(str(data["audit_forecast_seconds"]))
        or data["audit_forecast_rule"] != "2*103.162+120<900"
        or data["audit_cap_seconds"] != 900
    ):
        raise ArithmeticError("fixed fallback audit forecast changed")
    return dict(
        status="admitted" if bound < cap else "rejected",
        data_only=True,
        strict_bound_seconds=float(bound),
        whole_cap_seconds=900,
        reserve_within_cap_seconds=120,
        rule=data["audit_forecast_rule"],
        inputs=profile,
    )
