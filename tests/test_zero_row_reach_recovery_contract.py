"""Pinned recovery inputs and unchanged scientific rules."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from known_turn_zero_row_reach import gate as prior  # noqa: E402
from known_turn_zero_row_reach_recovery import gate  # noqa: E402
from known_turn_zero_row_reach_recovery.forecast import admission, profile  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def test_recovery_contract_preserves_original_rules() -> None:
    old = prior.contract(ROOT)
    data = gate.contract(ROOT)
    assert data == old
    assert [row["game"] for row in data["inputs"]] == list(gate.GAMES)
    assert len(gate.source_fingerprint(ROOT)) == 64


def test_data_only_forecast_is_unchanged() -> None:
    before = profile(ROOT)
    decision = admission(ROOT)
    assert before["changed_row_outcome_collected"] is False
    assert decision["forecast_seconds"] == pytest.approx(336.840)
    assert decision["internal_stop_seconds"] == 780
    assert decision["whole_cap_seconds"] == 900


def test_protocol_pin_rejects_mismatch(monkeypatch: pytest.MonkeyPatch) -> None:
    original = gate.digest

    def tampered(path: Path) -> str:
        if path == ROOT / gate.CONFIG:
            return "0" * 64
        return original(path)

    monkeypatch.setattr(gate, "digest", tampered)
    with pytest.raises(ArithmeticError, match="protocol changed"):
        gate.contract(ROOT)
