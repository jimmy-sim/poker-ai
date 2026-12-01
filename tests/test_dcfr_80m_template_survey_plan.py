"""Frozen known-template input and source binding tests."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from dcfr_80m_template_survey.gate import source_fingerprint  # noqa: E402
from dcfr_80m_template_survey.plan import (  # noqa: E402
    CANDIDATE,
    CONTROL,
    GAMES,
    LABELS,
    context,
    contract,
    paths,
    spot_path,
)


def test_fixed_published_grid_and_historical_sources() -> None:
    data = contract(ROOT)
    specs = paths()
    assert len(specs) == 8
    assert [spec.game for spec in specs[::2]] == list(GAMES)
    assert [spec.arm for spec in specs[::2]] == [CONTROL] * 4
    assert [spec.arm for spec in specs[1::2]] == [CANDIDATE] * 4
    assert LABELS == (40_000_000, 80_000_000)
    assert data["selection"]["previously_inspected"] is True
    assert len(source_fingerprint(ROOT)) == 64
    with pytest.raises(ValueError, match="outside fixed"):
        spot_path(ROOT, "not_registered")


def test_exact_turn_game_uses_fixed_public_spot() -> None:
    for game in GAMES:
        path = spot_path(ROOT, game)
        assert path.name == f"{game}.json"
        scoring = context(ROOT, game)
        assert scoring.partition is scoring.exact
        assert len(scoring.exact.keys) > 0
