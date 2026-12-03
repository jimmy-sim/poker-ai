"""Frozen two-known-case strength classification and complete grid."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from high_spr_dcfr_linear_average.plan import ARM, GAMES, LABELS  # noqa: E402
from high_spr_dcfr_linear_average.report import decision  # noqa: E402


def _cases(candidate_chips: tuple[float, float]) -> list[dict[str, object]]:
    controls = (0.006618212915771027, 0.0014451707540876768)
    return [
        dict(
            game=game,
            arm=arm,
            work_label=work,
            readout=readout,
            exploitability_chips=(
                candidate_chips[index] if arm == ARM else controls[index]
            ),
            whole_coverage=1.0,
            recall_violations=0,
        )
        for index, game in enumerate(GAMES)
        for arm in ("gamma2_control", ARM)
        for work in LABELS
        for readout in ("current", "average")
    ]


def test_declared_positive_negative_and_inconclusive_boundaries() -> None:
    assert decision(_cases((0.0050, 0.0010)))["classification"] == "positive"
    assert decision(_cases((0.0068, 0.0010)))["classification"] == "inconclusive"
    assert decision(_cases((0.0070, 0.0010)))["classification"] == "negative"


def test_absolute_gate_and_complete_grid() -> None:
    rows = _cases((0.0050, 0.0010))
    candidate = next(
        row
        for row in rows
        if row["arm"] == ARM
        and row["game"] == GAMES[0]
        and row["work_label"] == 80_000_000
        and row["readout"] == "average"
    )
    candidate["whole_coverage"] = 0.94
    assert decision(rows)["classification"] == "negative"
    with pytest.raises(ArithmeticError, match="sixteen"):
        decision(rows[:-1])
