"""Analytic and corruption checks for data-only saved-row arithmetic."""

# ruff: noqa: E402

import gzip
import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from high_spr_wet_row_recovery.core import audit_cell, compress_exact, rank_rows


def toy_cell() -> dict[str, Any]:
    row: dict[str, Any] = {
        "info": 0,
        "street": "turn",
        "hand": ["3c", "3d"],
        "board": ["2c", "2d", "2h", "2s"],
        "actions": [
            {"code": 1, "kind": "check", "amount": None},
            {"code": 2, "kind": "raise_to", "amount": 12},
        ],
        "candidate_probabilities": [0.75, 0.25],
        "signed_probabilities": [0.25, 0.75],
        "reach": 1.0,
        "conditional_action_values_chips": [-5.0, 3.0],
        "component_chips": -4.0,
    }
    return {
        "rows": [row],
        "candidate_chips": -3.0,
        "signed_chips": 1.0,
        "difference_chips": -4.0,
        "difference_initial_pots": -1.0,
        "component_sum_chips": -4.0,
        "street_components_chips": {"turn": -4.0, "river": 0.0},
        "favorable_chips": 0.0,
        "unfavorable_chips": -4.0,
        "reached_rows": 1,
        "nonzero_rows": 1,
        "terminal_mass_candidate": 1.0,
        "terminal_mass_signed": 1.0,
        "ranking": rank_rows([row]),
    }


def test_analytic_component_sign_and_root() -> None:
    result = audit_cell(toy_cell(), expected_signed=1.0, expected_candidate=-3.0)
    assert result["difference_chips"] == -4
    assert result["turn_chips"] == -4
    assert result["river_chips"] == 0
    assert result["ranking"]["unfavorable_concentration"] == "concentrated"
    assert result["representative_rows"][0]["hand"] == ["3c", "3d"]


def test_identical_policy_zero_and_unreachable_row() -> None:
    cell = toy_cell()
    row = cell["rows"][0]
    row["candidate_probabilities"] = [0.25, 0.75]
    row["component_chips"] = 0.0
    row2 = dict(row)
    row2.update(info=1, reach=0.0, conditional_action_values_chips=[None, None])
    cell["rows"].append(row2)
    cell.update(
        candidate_chips=1.0,
        difference_chips=0.0,
        difference_initial_pots=0.0,
        component_sum_chips=0.0,
        street_components_chips={"turn": 0.0, "river": 0.0},
        unfavorable_chips=0.0,
        nonzero_rows=0,
        ranking=rank_rows(cell["rows"]),
    )
    result = audit_cell(cell, expected_signed=1.0, expected_candidate=1.0)
    assert result["difference_chips"] == 0
    assert result["row_count"] == 2
    assert result["ranking"]["unfavorable_concentration"] == "not_applicable"


@pytest.mark.parametrize(
    ("change", "match"),
    [
        (lambda c: c["rows"][0].update(reach=-1), "reach"),
        (lambda c: c["rows"][0].update(component_chips=-3), "component"),
        (lambda c: c["rows"][0].update(board=["2c", "2c", "2h", "2s"]), "blocked"),
        (
            lambda c: c["rows"][0].update(candidate_probabilities=[0.6, 0.3]),
            "probability mass",
        ),
        (lambda c: c["rows"][0].update(candidate_probabilities=[1.0]), "vector length"),
        (lambda c: c["rows"].append(dict(c["rows"][0])), "duplicate"),
        (lambda c: c.update(terminal_mass_candidate=0.99), "terminal mass"),
        (
            lambda c: c["street_components_chips"].update(turn=-3),
            "turn fails strict chip reconciliation",
        ),
        (lambda c: c["ranking"].update(absolute_top_ten=[]), "ranking changed"),
    ],
)
def test_reject_corrupted_saved_rows(change: Any, match: str) -> None:
    cell = toy_cell()
    change(cell)
    with pytest.raises(ArithmeticError, match=match):
        audit_cell(cell, expected_signed=1.0, expected_candidate=-3.0)


def test_reject_altered_prior_root() -> None:
    with pytest.raises(ArithmeticError, match="candidate prior root"):
        audit_cell(toy_cell(), expected_signed=1.0, expected_candidate=-2.99)


def test_fixed_ranking_tie_break_and_signs() -> None:
    rows = [
        {"info": 2, "component_chips": -2.0},
        {"info": 1, "component_chips": 2.0},
        {"info": 0, "component_chips": -2.0},
    ]
    ranks = rank_rows(rows)
    assert ranks["absolute_top_ten"] == [0, 1, 2]
    assert ranks["unfavorable_top_five"] == [0, 2]
    assert ranks["favorable_top_five"] == [1]


def test_lossless_gzip_and_altered_or_missing_input(tmp_path: Path) -> None:
    raw = tmp_path / "saved.json"
    raw.write_bytes(b'{"rows":[]}\n' * 100)
    import hashlib

    digest = hashlib.sha256(raw.read_bytes()).hexdigest()
    target = tmp_path / "rows.json.gz"
    record = compress_exact(raw, target, raw.stat().st_size, digest)
    assert gzip.decompress(target.read_bytes()) == raw.read_bytes()
    assert record["recovered_sha256"] == digest
    second = tmp_path / "rows-second.json.gz"
    assert (
        compress_exact(raw, second, raw.stat().st_size, digest)["gzip_sha256"]
        == record["gzip_sha256"]
    )
    raw.write_bytes(raw.read_bytes() + b"changed")
    with pytest.raises(ArithmeticError, match="length changed"):
        compress_exact(raw, tmp_path / "altered.gz", record["raw_bytes"], digest)
    with pytest.raises(FileNotFoundError):
        compress_exact(tmp_path / "missing.json", tmp_path / "missing.gz", 1, digest)
