"""Pin the prospective contract and test safe admission arithmetic."""

import json
from pathlib import Path

import pytest
from exact_turn_residual_concentration import forecast
from exact_turn_residual_concentration.plan import CONFIG, GAMES, PROTOCOL, contract


def test_published_contract_binds_eight_old_policy_files() -> None:
    root = Path(__file__).resolve().parents[1]
    data = contract(root)
    assert (root / CONFIG).is_file() and (root / PROTOCOL).is_file()
    assert data["known_games"] == list(GAMES)
    assert len(data["inputs"]) == 8
    assert data["no_new_training"] is True
    assert data["no_new_reference_output"] is True


def test_forecast_uses_original_clock_and_strict_bound(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    old = tmp_path / forecast.OLD_REPORT
    old.mkdir(parents=True)
    (old / "job-state.json").write_text(
        json.dumps({"status": "passed", "observed_wall_seconds": 197.81818400000338})
    )
    frozen = {
        "compute": {
            "prior_upward_rounded_seconds": 197.819,
            "prior_report_whole_seconds": 197.818184,
            "trace_save_reserve_within_cap_seconds": 120,
            "trace_cap_seconds": 900,
            "strict_forecast_seconds": 515.638,
        }
    }
    monkeypatch.setattr(forecast, "contract", lambda _root: frozen)
    monkeypatch.setattr(forecast, "require_archive", lambda *_args: None)
    assert forecast.forecast(tmp_path)["status"] == "admitted"
    (old / "job-state.json").write_text(
        json.dumps({"status": "passed", "observed_wall_seconds": 197.820})
    )
    with pytest.raises(ArithmeticError, match="clock or bound"):
        forecast.forecast(tmp_path)
