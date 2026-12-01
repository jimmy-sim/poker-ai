"""Fixed high-SPR contract, path order and strict forecast tests."""

import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from dcfr_high_spr_accounting.forecast import (  # noqa: E402
    audit_forecast,
    own_forecast,
)
from dcfr_high_spr_accounting.plan import (  # noqa: E402
    MAX_RSS,
    context,
    contract,
    paths,
    spot_path,
)


def profile_record(seconds_per_path: float = 1.0) -> dict[str, Any]:
    """Make exactly twelve complete 5m paths in the fixed partition."""
    specs = paths()
    workers = []
    for slot in (0, 1):
        summaries = []
        for index in range(slot, 12, 2):
            spec = specs[index % 4]
            summaries.append(
                dict(
                    index=index,
                    repeat=index // 4,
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
        assignments=[list(range(0, 12, 2)), list(range(1, 12, 2))],
        seconds=100.0,
        workers=workers,
    )


def test_published_contract_and_fixed_known_inputs() -> None:
    data = contract(ROOT)
    assert data["previously_inspected"] is True
    assert data["pr138_replay"] is False
    assert [(p.game, p.arm, p.seed) for p in paths()] == [
        ("dry_high_oop", "historical_signed_linear_control", 0),
        ("dry_high_oop", "historical_dcfr_isolated_accounting_candidate", 0),
        ("wet_high_ip", "historical_signed_linear_control", 0),
        ("wet_high_ip", "historical_dcfr_isolated_accounting_candidate", 0),
    ]
    assert spot_path(ROOT, "dry_high_oop").name == "dry_high_oop.json"
    with pytest.raises(ValueError, match="outside"):
        spot_path(ROOT, "fresh_low_dry_oop")


def test_forecast_requires_all_repeats_and_rejects_large_path() -> None:
    record = profile_record()
    decision = own_forecast(record)
    assert decision["status"] == "admitted"
    assert decision["profile_paths"] == 12
    record["workers"][0]["messages"][0]["summary"]["summaries"][0][
        "whole_path_seconds"
    ] = 500.0
    assert own_forecast(record)["status"] == "rejected"
    incomplete = profile_record()
    incomplete["workers"][0]["messages"][0]["summary"]["summaries"].pop()
    with pytest.raises(ArithmeticError, match="missing"):
        own_forecast(incomplete)
    over_memory = profile_record()
    over_memory["workers"][0]["messages"][0]["summary"]["summaries"][0][
        "worker_peak_rss_bytes"
    ] = MAX_RSS
    with pytest.raises(ArithmeticError, match="memory"):
        own_forecast(over_memory)


def test_reference_forecast_is_pinned_comparison_only() -> None:
    decision = audit_forecast(ROOT)
    assert decision["status"] == "admitted"
    assert decision["cases"] == 16
    assert decision["strict_bound_seconds"] == 375.364


@pytest.mark.parametrize("game", ("dry_high_oop", "wet_high_ip"))
def test_fixed_known_game_builds_one_exact_tree_without_recall_error(
    game: str,
) -> None:
    scoring = context(ROOT, game)
    assert scoring.exact is scoring.partition
    assert len(scoring.exact.player) > 0
    assert len(scoring.exact.player) <= 200_000
