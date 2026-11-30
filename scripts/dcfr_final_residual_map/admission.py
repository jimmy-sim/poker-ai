"""Data-only forecast from the pinned historical 48-policy report clock."""

from pathlib import Path
from typing import Any

from known_mixture_residual_map.admission import forecast as prior_forecast

from dcfr_final_residual_map.plan import contract


def forecast(root: Path) -> dict[str, Any]:
    """Reuse the published source-bound clock and reject cap equality."""
    data = contract(root)
    prior = prior_forecast(root)
    if (
        prior["prior_report_seconds_rounded_up"]
        != data["prior_report_seconds_rounded_up"]
        or prior["forecast_seconds"] != data["forecast_seconds"]
        or prior["own_cap_seconds"] != data["own_cap_seconds"]
        or prior["reserve_within_cap_seconds"] != data["failure_save_reserve_seconds"]
    ):
        raise ArithmeticError("pinned prior clock or conservative bound changed")
    return prior
