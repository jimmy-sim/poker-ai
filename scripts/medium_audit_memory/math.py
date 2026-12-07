"""Frozen memory forecast and complete audit reconciliation."""

from __future__ import annotations

import math
from typing import Any


def forecast(
    load_seconds: list[float], contract: dict[str, Any]
) -> dict[str, float | str]:
    """Apply only the prospectively fixed conservative admission equation."""
    if len(load_seconds) != contract["native_case_count"] or any(
        not math.isfinite(t) or t <= 0 for t in load_seconds
    ):
        raise ArithmeticError("complete positive cold-load profile required")
    load = len(load_seconds) * max(load_seconds)
    native = (
        math.ceil(
            contract["prior_48_case_native_seconds"] * len(load_seconds) / 48 * 1000
        )
        / 1000
    )
    bound = (
        contract["conservative_multiplier"]
        * (
            load
            + native
            + contract["forward_root_count"]
            * contract["forward_allowance_each_seconds"]
        )
        + contract["forecast_fixed_reserve_seconds"]
    )
    return dict(
        status="admitted"
        if bound < contract["audit_whole_cap_seconds"]
        else "rejected",
        load_bound_seconds=load,
        native_allowance_seconds=native,
        strict_bound_seconds=bound,
    )


def reconcile(rows: list[dict[str, Any]], contract: dict[str, Any]) -> dict[str, Any]:
    """Require all eight scalar and 24 fixed-opponent cells; no pooled masking."""
    expected = [(game, arm) for game in contract["games"] for arm in contract["arms"]]
    if [(r.get("game"), r.get("arm")) for r in rows] != expected:
        raise ArithmeticError("incomplete or reordered audit cases")
    scalar_errors: list[float] = []
    return_errors: list[float] = []
    for row in rows:
        if [r.get("opponent") for r in row["returns"]] != contract["opponents"]:
            raise ArithmeticError("incomplete or reordered fixed opponents")
        scalar_errors.append(float(row["scalar_error_chips"]))
        return_errors.extend(float(r["error_chips"]) for r in row["returns"])
        if row["peak_rss_bytes"] >= contract["rss_cap_bytes_strict"]:
            raise ArithmeticError("child RSS guard failed")
    errors = scalar_errors + return_errors
    if any(
        not math.isfinite(e)
        or e < 0
        or e >= contract["absolute_error_tolerance_chips_strict"]
        for e in errors
    ):
        raise ArithmeticError("independent scalar or return mismatch")
    return dict(
        scalar_count=len(scalar_errors),
        return_count=len(return_errors),
        maximum_scalar_error_chips=max(scalar_errors),
        maximum_return_error_chips=max(return_errors),
    )
