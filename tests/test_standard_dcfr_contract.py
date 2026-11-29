"""Fictional fixed-grid and fail-closed admission checks."""

import sys
from copy import deepcopy
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from known_turn_standard_dcfr.forecast import forecast  # noqa: E402
from known_turn_standard_dcfr.gate import (  # noqa: E402
    PROOF,
    SOURCE,
    source_fingerprint,
)
from known_turn_standard_dcfr.plan import (  # noqa: E402
    ARM,
    GAMES,
    LABELS,
    PROFILE_WORK,
    READOUTS,
    contract,
    paths,
)
from known_turn_standard_dcfr.report import (  # noqa: E402
    PRIOR_ARM,
    decision,
    paired,
)


def profile() -> dict[str, Any]:
    """Make a fictional complete 12-path, two-worker profile."""
    specs = paths()
    rows = [
        dict(
            index=index,
            repeat=index // 4,
            path=dict(
                index=specs[index % 4].index,
                game=specs[index % 4].game,
                arm=specs[index % 4].arm,
                seed=0,
            ),
            captures=2,
            final_work=PROFILE_WORK,
            whole_path_seconds=2.0,
            worker_peak_rss_bytes=100_000_000,
        )
        for index in range(12)
    ]
    assignments = [list(range(0, 12, 2)), list(range(1, 12, 2))]
    return dict(
        status="completed",
        worker_count=2,
        assignments=assignments,
        seconds=30.0,
        workers=[
            dict(
                exitcode=0,
                messages=[
                    dict(kind="done", summary=dict(summaries=[rows[i] for i in group]))
                ],
            )
            for group in assignments
        ],
    )


def grid(values: tuple[float, ...]) -> list[dict[str, Any]]:
    """Construct fictional matched scores, never reading real outcomes."""
    rows = []
    for index, game in enumerate(GAMES):
        for label, actual in zip(
            LABELS, (10_117_956, 20_235_912, 40_205_562), strict=True
        ):
            for readout in READOUTS:
                for arm, value in ((PRIOR_ARM, 0.01), (ARM, values[index])):
                    rows.append(
                        dict(
                            game=game,
                            arm=arm,
                            work_label=label,
                            readout=readout,
                            actual_node_work=actual,
                            exploitability_fraction_initial_pot=value,
                            whole_coverage=1.0,
                            recall_violations=0,
                        )
                    )
    return rows


def test_published_contract_source_pin_and_classification() -> None:
    assert contract(ROOT)["issue"] == 4
    assert SOURCE == Path("results/known-turn-standard-dcfr/repaired-source-checks")
    assert PROOF == Path("results/known-turn-standard-dcfr/repaired-proof")
    assert len(source_fingerprint(ROOT)) == 64
    good = grid((0.008, 0.008, 0.008, 0.01))
    assert len(paired(good)) == 24
    assert decision(good)["classification"] == "positive"
    assert decision(grid((0.008, 0.008, 0.011, 0.008)))["classification"] == "negative"
    assert decision(grid((0.0095,) * 4))["classification"] == "inconclusive"


def test_profile_admission_rejects_incomplete_or_overcap() -> None:
    record = profile()
    assert forecast(record)["status"] == "admitted"
    for change in ("missing", "memory", "cap", "binding"):
        broken = deepcopy(record)
        first = broken["workers"][0]["messages"][0]["summary"]["summaries"]
        if change == "missing":
            first.pop()
        elif change == "memory":
            first[0]["worker_peak_rss_bytes"] = 1_500_000_000
        elif change == "cap":
            broken["seconds"] = 900
        else:
            first[0]["path"]["seed"] = 1
        with pytest.raises(ArithmeticError):
            forecast(broken)
    slow = profile()
    for worker in slow["workers"]:
        for row in worker["messages"][0]["summary"]["summaries"]:
            row["whole_path_seconds"] = 100.0
    assert forecast(slow)["status"] == "rejected"
