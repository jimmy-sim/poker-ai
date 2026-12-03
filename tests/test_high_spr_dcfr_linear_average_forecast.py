"""Admission formula checks independent of poker policy outcomes."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from high_spr_dcfr_linear_average.forecast import (  # noqa: E402
    audit_forecast,
    own_forecast,
)
from high_spr_dcfr_linear_average.plan import GAMES  # noqa: E402


def _profile(seconds: float) -> dict[str, object]:
    return dict(
        status="completed",
        whole_seconds=100.0,
        paths=[
            dict(
                game=game,
                repeat=repeat,
                actual_profile_work=5_000_000,
                whole_path_seconds=seconds,
                peak_rss_bytes=100_000_000,
            )
            for game in GAMES
            for repeat in range(3)
        ],
    )


def test_conservative_slowest_repeats_and_strict_bound() -> None:
    decision = own_forecast(_profile(10.0))
    assert decision["T_seconds"] == 320.0
    assert decision["strict_bound_seconds"] == 880.0
    assert decision["status"] == "admitted"
    assert own_forecast(_profile(40.0))["status"] == "rejected"


def test_incomplete_or_over_memory_profile_rejected() -> None:
    missing = _profile(10.0)
    paths = missing["paths"]
    assert isinstance(paths, list)
    paths.pop()
    with pytest.raises(ArithmeticError, match="six complete"):
        own_forecast(missing)
    over = _profile(10.0)
    rows = over["paths"]
    assert isinstance(rows, list)
    rows[0]["peak_rss_bytes"] = 1_500_000_000
    with pytest.raises(ArithmeticError, match="incomplete"):
        own_forecast(over)


def test_fixed_reference_forecast() -> None:
    result = audit_forecast(124.245165667)
    assert result["status"] == "admitted"
    assert result["strict_bound_seconds"] == 302.124
    with pytest.raises(ArithmeticError, match="frozen"):
        audit_forecast(124.245165668)
