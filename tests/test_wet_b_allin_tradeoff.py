"""No real saved-policy score is calculated in source qualification tests."""

import hashlib
import json
import sys
import time
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import wet_b_allin_tradeoff as trace  # noqa: E402


def _row(info: int, component: float) -> dict[str, Any]:
    return {"info": info, "component_chips": component}


def test_rank_includes_both_signs_and_breaks_ties_by_index() -> None:
    rows = [_row(4, -2), _row(3, 2), _row(2, 1), _row(1, 0), _row(0, -2)]
    assert trace.rank_rows(rows) == {
        "absolute_top_ten": [0, 3, 4, 2],
        "favorable_top_five": [3, 2],
        "unfavorable_top_five": [0, 4],
    }


def test_published_archive_rejects_altered_and_missing_bytes(tmp_path: Path) -> None:
    folder = tmp_path / "results/public-allin-switch/own"
    folder.mkdir(parents=True)
    path = folder / "wet-b.json"
    with pytest.raises(FileNotFoundError):
        trace.published(tmp_path, "wet-b")
    path.write_text('{"schema":"public-allin-own-v1","spot":"wet-b"}')
    with pytest.raises(ArithmeticError, match="bytes changed"):
        trace.published(tmp_path, "wet-b")
    original = trace.RAW_SHA256["wet-b"]
    try:
        trace.RAW_SHA256["wet-b"] = hashlib.sha256(path.read_bytes()).hexdigest()
        assert trace.published(tmp_path, "wet-b")["spot"] == "wet-b"
        path.write_text('{"schema":"wrong","spot":"wet-b"}')
        trace.RAW_SHA256["wet-b"] = hashlib.sha256(path.read_bytes()).hexdigest()
        with pytest.raises(ArithmeticError, match="identity"):
            trace.published(tmp_path, "wet-b")
    finally:
        trace.RAW_SHA256["wet-b"] = original


def test_admission_fixed_forecast_and_no_overwrite(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(trace, "metadata", lambda *_: {})
    profile = tmp_path / "profile.json"
    profile.write_text(
        json.dumps(
            {
                "schema": "wet-b-tradeoff-profile-v1",
                "spots": [
                    {"spot": "dry-b", "load_seconds": 10},
                    {"spot": "wet-b", "load_seconds": 11},
                ],
                "metadata": {"runtime_seconds": 21, "peak_rss_bytes": 1000},
            }
        )
    )
    (tmp_path / "uv.lock").write_bytes(b"lock")
    output = tmp_path / "admission.json"
    trace.admit(tmp_path, profile, output, time.monotonic())
    record = json.loads(output.read_text())
    assert record["admitted"] is True
    assert record["forecast_seconds"] == 642
    with pytest.raises(FileExistsError):
        trace.write_new(output, record)


def test_failed_forecast_is_retained(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(trace, "metadata", lambda *_: {})
    profile = tmp_path / "profile.json"
    profile.write_text(
        json.dumps(
            {
                "schema": "wet-b-tradeoff-profile-v1",
                "spots": [
                    {"spot": "dry-b", "load_seconds": 80},
                    {"spot": "wet-b", "load_seconds": 80},
                ],
                "metadata": {"runtime_seconds": 160, "peak_rss_bytes": 1000},
            }
        )
    )
    (tmp_path / "uv.lock").write_bytes(b"lock")
    output = tmp_path / "failed.json"
    with pytest.raises(ArithmeticError, match="admission failed"):
        trace.admit(tmp_path, profile, output, time.monotonic())
    assert json.loads(output.read_text())["admitted"] is False


def test_own_rejects_absent_published_admission(tmp_path: Path) -> None:
    input_path = tmp_path / "input.json"
    input_path.write_text('{"schema":"wet-b-tradeoff-admission-v1","admitted":true}')
    with pytest.raises(FileNotFoundError):
        trace.own(tmp_path, input_path, tmp_path / "own", time.monotonic())
