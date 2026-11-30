"""Prospective contract, partition and conservative-clock tests."""

import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from known_turn_dcfr_80m.forecast import audit_forecast, own_forecast  # noqa: E402
from known_turn_dcfr_80m.plan import (  # noqa: E402
    ACTUAL_WORK,
    CANDIDATE,
    CONTROL,
    GAMES,
    contract,
    paths,
)


def test_published_contract_and_fixed_partition() -> None:
    """Use all four already known games and the exact dry/wet worker order."""
    root = Path(__file__).resolve().parents[1]
    data = contract(root)
    specs = paths()
    assert len(specs) == 8 and ACTUAL_WORK == (40_205_562, 80_144_862)
    assert [(spec.game, spec.arm) for spec in specs[::2]] == [
        (GAMES[0], CONTROL),
        (GAMES[0], CANDIDATE),
        (GAMES[2], CONTROL),
        (GAMES[2], CANDIDATE),
    ]
    assert [(spec.game, spec.arm) for spec in specs[1::2]] == [
        (GAMES[1], CONTROL),
        (GAMES[1], CANDIDATE),
        (GAMES[3], CONTROL),
        (GAMES[3], CANDIDATE),
    ]
    assert len(data["metrics"]["fixed_decision_rows"]) == 4
    assert audit_forecast(root)["strict_bound_seconds"] == 630.726


def fake_profile(seconds: float) -> dict[str, Any]:
    """Construct a fictional complete grid without touching real policy inputs."""
    specs = paths()
    workers = []
    for parity in (0, 1):
        rows = []
        for index in range(parity, 24, 2):
            spec = specs[index % 8]
            rows.append(
                dict(
                    index=index,
                    repeat=index // 8,
                    path=dict(index=spec.index, game=spec.game, arm=spec.arm, seed=0),
                    captures=2,
                    final_work=5_058_978,
                    whole_path_seconds=seconds,
                    worker_peak_rss_bytes=1000,
                )
            )
        workers.append(
            dict(exitcode=0, messages=[dict(kind="done", summary=dict(summaries=rows))])
        )
    return dict(
        status="completed",
        worker_count=2,
        assignments=[list(range(0, 24, 2)), list(range(1, 24, 2))],
        seconds=100,
        workers=workers,
    )


def test_fictional_profile_admission_and_rejection() -> None:
    """Enforce the fixed profile inventory, bound and no missing repeats."""
    small = fake_profile(10)
    assert own_forecast(small)["status"] == "admitted"
    large = fake_profile(500)
    assert own_forecast(large)["status"] == "rejected"
    small["workers"][0]["messages"][0]["summary"]["summaries"].pop()
    with pytest.raises(ArithmeticError):
        own_forecast(small)
