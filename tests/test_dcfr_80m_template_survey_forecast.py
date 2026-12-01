"""Independent fixed-grid conservative admission tests."""

import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from dcfr_80m_template_survey.forecast import own_forecast  # noqa: E402
from dcfr_80m_template_survey.plan import MAX_RSS, paths  # noqa: E402


def profile_record(seconds_per_path: float = 1.0) -> dict[str, Any]:
    """Make all 24 synthetic complete rows in the fixed two-worker partition."""
    specs = paths()
    workers = []
    for slot in (0, 1):
        summaries = []
        for index in range(slot, 24, 2):
            spec = specs[index % 8]
            summaries.append(
                dict(
                    index=index,
                    repeat=index // 8,
                    path=dict(index=spec.index, game=spec.game, arm=spec.arm, seed=0),
                    captures=2,
                    final_work=5_000_001,
                    whole_path_seconds=seconds_per_path,
                    worker_peak_rss_bytes=1_000_000,
                )
            )
        workers.append(
            dict(
                exitcode=0,
                messages=[dict(kind="done", summary=dict(summaries=summaries))],
            )
        )
    return dict(
        status="completed",
        worker_count=2,
        assignments=[list(range(0, 24, 2)), list(range(1, 24, 2))],
        seconds=100.0,
        workers=workers,
    )


def test_admission_uses_maximum_of_three_repeats_and_strict_bound() -> None:
    record = profile_record()
    decision = own_forecast(record)
    assert decision["status"] == "admitted"
    assert decision["profile_paths"] == 24
    assert decision["strict_bound_seconds"] < 7_200
    record["workers"][0]["messages"][0]["summary"]["summaries"][0][
        "whole_path_seconds"
    ] = 500.0
    assert own_forecast(record)["status"] == "rejected"


def test_incomplete_or_at_cap_profile_rejected() -> None:
    record = profile_record()
    record["workers"][0]["messages"][0]["summary"]["summaries"].pop()
    with pytest.raises(ArithmeticError, match="missing"):
        own_forecast(record)
    record = profile_record()
    record["workers"][0]["messages"][0]["summary"]["summaries"][0][
        "worker_peak_rss_bytes"
    ] = MAX_RSS
    with pytest.raises(ArithmeticError, match="memory"):
        own_forecast(record)
