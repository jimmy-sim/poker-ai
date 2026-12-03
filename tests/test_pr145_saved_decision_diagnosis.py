"""Synthetic arithmetic and archive guards for one read-only diagnosis."""

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from pr145_saved_decision_diagnosis import (  # noqa: E402
    PINS,
    compare,
    grid,
    positive_ranked,
    published_representative,
    ranked,
    reconcile,
    verify_members,
)


def test_baseline_headroom_and_relative_gain() -> None:
    low = compare(0.0005, 0.0001)
    assert low["baseline_floor_precludes_threshold"] is True
    assert low["practical_gain_pass"] is False
    assert low["practical_shortfall_initial_pots"] == pytest.approx(0.0006)
    assert low["relative_reduction"] == pytest.approx(0.8)
    high = compare(0.004, 0.002)
    assert high["practical_gain_pass"] is True
    assert high["absolute_gain_initial_pots"] == pytest.approx(0.002)


def test_tied_row_ranking_and_additive_reconciliation() -> None:
    assert ranked([0.2, 0.4, 0.4, 0.1]) == [1, 2, 0]
    assert positive_ranked([0.2, 0.4, 0.4, 0.0]) == [1, 2, 0]
    with pytest.raises(ArithmeticError):
        positive_ranked([0.2, 0.0, 0.0])
    case: dict[str, Any] = {
        "turn_row_contributions_chips": [0.2, 0.3],
        "river_row_contributions_chips": [0.5],
        "turn_contribution_chips": 0.5,
        "river_contribution_chips": 0.5,
        "exploitability_chips": 1.0,
    }
    assert reconcile(case)["reconciliation_error_chips"] == 0
    case["river_row_contributions_chips"] = [0.6]
    with pytest.raises(ArithmeticError):
        reconcile(case)


def test_incomplete_fixed_grid_rejected() -> None:
    with pytest.raises(ArithmeticError):
        grid([])


def test_missing_published_node_detail_rejected() -> None:
    with pytest.raises(ArithmeticError, match="incomplete"):
        published_representative([], [0.2, 0.3, 0.4])


@pytest.mark.parametrize("change", ["missing", "altered", "extra"])
def test_archive_member_failure(tmp_path: Path, change: str) -> None:
    folder = tmp_path / "archive"
    folder.mkdir()
    payload = b"saved"
    member = folder / "record.json"
    member.write_bytes(payload)
    (folder / "manifest.json").write_text(
        json.dumps(
            {
                "files": [
                    {
                        "file": "record.json",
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
        member.write_bytes(b"changed")
    else:
        (folder / "extra.json").write_bytes(b"extra")
    with pytest.raises(ArithmeticError):
        verify_members(folder)


def test_published_report_pin() -> None:
    path = ROOT / "results/pr144-report-recovery/report/raw-report.json.gz"
    assert (
        hashlib.sha256(path.read_bytes()).hexdigest()
        == PINS["results/pr144-report-recovery/report/raw-report.json.gz"]
    )
