"""Boundary and grid tests for the frozen known-case decision rule."""

import pytest
from high_spr_street_splice.report import decision


def _rows(candidate: tuple[float, float]) -> list[dict[str, object]]:
    result: list[dict[str, object]] = []
    for game, control, value in zip(
        ("high_dry_oop_a", "high_wet_ip_b"),
        (0.006618212915771027, 0.0014451707540876768),
        candidate,
        strict=True,
    ):
        for work in (40_000_000, 80_000_000):
            result.append(
                dict(
                    game=game,
                    work_label=work,
                    exploitability_fraction_initial_pot=value / 4,
                    control_exploitability_chips=control,
                    whole_coverage=1.0,
                    recall_violations=0,
                )
            )
    return result


def test_positive_requires_both_absolute_and_relative_gain() -> None:
    result = decision(_rows((0.0055, 0.0012)))
    assert result["classification"] == "positive"


def test_regression_and_missing_absolute_gate_are_negative() -> None:
    assert decision(_rows((0.0069, 0.0012)))["classification"] == "negative"
    rows = _rows((0.0055, 0.0012))
    rows[3]["whole_coverage"] = 0.94
    assert decision(rows)["classification"] == "negative"


def test_small_gain_is_inconclusive_and_grid_is_fixed() -> None:
    assert decision(_rows((0.0066, 0.00144)))["classification"] == "inconclusive"
    with pytest.raises(ArithmeticError):
        decision(_rows((0.0055, 0.0012))[:-1])
