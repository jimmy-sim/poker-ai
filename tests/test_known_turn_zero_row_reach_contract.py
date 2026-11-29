"""Prospective PR126 parent pins and data-only compute arithmetic."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from known_turn_zero_row_reach import gate  # noqa: E402
from known_turn_zero_row_reach.forecast import admission, profile  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def test_published_contract_and_parent_inputs() -> None:
    data = gate.contract(ROOT)
    assert data["issue"] == 4
    assert [row["game"] for row in data["inputs"]] == list(gate.GAMES)
    assert data["no_training"] and data["no_new_policy"]
    assert len(gate.source_fingerprint(ROOT)) == 64


def test_data_only_forecast_uses_pinned_prior_clock() -> None:
    prior = profile(ROOT)
    decision = admission(ROOT)
    assert prior["changed_row_outcome_collected"] is False
    assert decision["forecast_seconds"] == pytest.approx(336.840)
    assert decision["forecast_seconds"] < decision["whole_cap_seconds"]


def test_protocol_pin_rejects_mismatch(monkeypatch: pytest.MonkeyPatch) -> None:
    original = gate.digest

    def tampered(path: Path) -> str:
        if path == ROOT / gate.CONFIG:
            return "0" * 64
        return original(path)

    monkeypatch.setattr(gate, "digest", tampered)
    with pytest.raises(ArithmeticError, match="protocol changed"):
        gate.contract(ROOT)
