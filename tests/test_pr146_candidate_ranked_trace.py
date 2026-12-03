"""Synthetic safeguards for one fixed candidate-ranked saved-policy trace."""

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from pr145_saved_decision_diagnosis import verify_members  # noqa: E402
from pr146_candidate_ranked_trace import (  # noqa: E402
    PINS,
    cases_by_key,
    rank_rows,
    reconcile,
    require_identity,
)


def test_fixed_positive_ranking_ties_and_shortage() -> None:
    assert rank_rows([0.0, 0.4, 0.2, 0.4], 3) == [1, 3, 2]
    with pytest.raises(ArithmeticError, match="fewer positive"):
        rank_rows([0.0, 0.2], 2)
    with pytest.raises(ArithmeticError, match="invalid"):
        rank_rows([float("nan")], 1)


def test_four_saved_cases_required() -> None:
    with pytest.raises(ArithmeticError, match="fixed four-case"):
        cases_by_key({"cases": []})


def test_reconciliation_rejects_row_and_scalar_changes() -> None:
    case: dict[str, Any] = {
        "turn_row_contributions_chips": [0.2, 0.3],
        "river_row_contributions_chips": [0.1, 0.4],
        "turn_contribution_chips": 0.5,
        "river_contribution_chips": 0.5,
        "exploitability_chips": 1.0,
    }
    assert reconcile(case, [0.3, 0.7], "TURN") == pytest.approx(0.0)
    with pytest.raises(ArithmeticError, match="accounting"):
        reconcile(case, [0.3, 0.701], "TURN")
    case["exploitability_chips"] = 1.1
    with pytest.raises(ArithmeticError, match="accounting"):
        reconcile(case, [0.3, 0.7], "TURN")


def test_selected_identity_rejects_wrong_cards_or_row() -> None:
    identity = {
        "street": "TURN",
        "exact_info": 71,
        "hole": ["6c", "9d"],
        "board": ["4h", "7c", "Ad", "Kd"],
        "legal_actions": ["fold", "call"],
    }
    require_identity(identity, "TURN", 71)
    with pytest.raises(ArithmeticError, match="identity"):
        require_identity(identity, "TURN", 72)
    identity["board"] = ["4h"]
    with pytest.raises(ArithmeticError, match="incomplete"):
        require_identity(identity, "TURN", 71)


@pytest.mark.parametrize("change", ["missing", "altered", "extra"])
def test_archive_guard_rejects_bad_members(tmp_path: Path, change: str) -> None:
    folder = tmp_path / "archive"
    folder.mkdir()
    payload = b"saved"
    member = folder / "raw.json"
    member.write_bytes(payload)
    (folder / "manifest.json").write_text(
        json.dumps(
            {
                "files": [
                    {
                        "file": member.name,
                        "bytes": len(payload),
                        "sha256": hashlib.sha256(payload).hexdigest(),
                    }
                ]
            }
        )
    )
    if change == "missing":
        member.unlink()
    elif change == "altered":
        member.write_bytes(b"altered")
    else:
        (folder / "unlisted").write_bytes(b"unlisted")
    with pytest.raises(ArithmeticError, match="archive"):
        verify_members(folder)


def test_published_input_pins() -> None:
    for path, expected in PINS.items():
        assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == expected
