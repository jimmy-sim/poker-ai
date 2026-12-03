"""Synthetic safeguards for the fixed saved-checkpoint comparison."""

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from dcfr_high_spr_80m_new_physical.plan import CANDIDATE, CONTROL  # noqa: E402
from pr145_saved_decision_diagnosis import verify_members  # noqa: E402
from pr146_candidate_ranked_trace import reconcile  # noqa: E402
from pr147_saved_checkpoint_persistence import (  # noqa: E402
    PINS,
    TARGETS,
    comparisons,
    fixed_rows,
    grid,
    persistence,
    ratio,
    require_capture,
    require_identity,
)


def synthetic_grid() -> list[dict[str, Any]]:
    """Generate the fixed four-input, two-arm, two-work, two-readout shape."""
    return [
        dict(game=game, arm=arm, work_label=work, readout=readout)
        for game in (
            "high_dry_oop_a",
            "high_wet_ip_a",
            "high_dry_oop_b",
            "high_wet_ip_b",
        )
        for arm, average in ((CONTROL, "linear_average"), (CANDIDATE, "average"))
        for work in (40_000_000, 80_000_000)
        for readout in ("current", average)
    ]


def test_complete_grid_rejects_missing_and_duplicate() -> None:
    rows = synthetic_grid()
    assert len(grid(rows)) == 16
    with pytest.raises(ArithmeticError, match="32-case"):
        grid(rows[:-1])
    with pytest.raises(ArithmeticError, match="32-case"):
        grid(rows[:-1] + [rows[0]])


def test_fixed_rows_reject_changed_identity_order_and_group() -> None:
    spots: list[dict[str, Any]] = []
    for game, (street, indices) in TARGETS.items():
        rows = [
            dict(
                rank=rank,
                exact_info=info,
                hole=["8c", "8d"]
                if game == "high_wet_ip_b" and rank <= 26
                else ["7h", "Js"],
            )
            for rank, info in enumerate(indices, 1)
        ]
        spots.append(
            dict(game=game, street=street, selected_indices=list(indices), rows=rows)
        )
    assert {
        key: len(value) for key, value in fixed_rows({"inputs": spots}).items()
    } == {
        "high_dry_oop_a": 3,
        "high_wet_ip_b": 32,
    }
    spots[0]["rows"][0]["exact_info"] = -1
    with pytest.raises(ArithmeticError, match="row selection"):
        fixed_rows({"inputs": spots})
    spots[0]["rows"][0]["exact_info"] = 71
    spots[1]["rows"][0]["hole"] = ["7h", "Js"]
    with pytest.raises(ArithmeticError, match="subgroup"):
        fixed_rows({"inputs": spots})


def test_ratio_and_descriptive_persistence_boundary() -> None:
    assert ratio(2.0, 0.0) is None
    assert ratio(2.0, 1e-12) is None
    assert ratio(2.0, 4.0) == 0.5
    assert persistence(1.1e-6, 2e-6)
    assert not persistence(1e-6, 2e-6)
    assert not persistence(0.49, 1.0)
    assert not persistence(1.0, 0.0)


def test_all_prescribed_contrasts_retained() -> None:
    cases = [
        dict(
            row,
            fixed_group_chips=(2e-6 if row["work_label"] == 40_000_000 else 1.1e-6),
            exploitability_chips=(0.2 if row["work_label"] == 40_000_000 else 0.1),
        )
        for row in synthetic_grid()
        if row["game"] in TARGETS
    ]
    result = comparisons(cases)
    assert {key: len(value) for key, value in result.items()} == {
        "across_work": 4,
        "current_average": 8,
        "paired": 8,
    }
    assert all(row["descriptively_persistent"] for row in result["across_work"])
    assert all(
        row["group_change_chips"] == pytest.approx(-0.9e-6)
        for row in result["across_work"]
    )
    with pytest.raises(ArithmeticError, match="sixteen"):
        comparisons(cases[:-1])


def test_saved_identity_and_receipt_guard() -> None:
    identity = dict(
        exact_info=71,
        street="TURN",
        seat=1,
        hole=["6c", "9d"],
        board=["4h", "7c", "Ad", "Kd"],
        pot_chips=8,
        legal_actions=["fold", "call"],
    )
    require_identity(identity, dict(identity))
    changed = dict(identity, board=["4h", "7c", "Ad", "Kh"])
    with pytest.raises(ArithmeticError, match="identity"):
        require_identity(identity, changed)
    with pytest.raises(ArithmeticError, match="identity"):
        require_identity(
            identity,
            {name: value for name, value in identity.items() if name != "pot_chips"},
        )
    saved = dict(
        policy_sha256="abc", exploitability_chips=0.25, native_maximum_error_chips=0.0
    )
    capture = dict(
        receipt={"policy_sha256": "abc"},
        score={"metrics": {"exact_exploitability_chips": 0.25}},
    )
    assert require_capture(capture, saved) == 0.25
    with pytest.raises(ArithmeticError, match="policy"):
        require_capture(capture, dict(saved, policy_sha256="def"))
    with pytest.raises(ArithmeticError, match="scalar"):
        require_capture(capture, dict(saved, native_maximum_error_chips=1e-8))


def test_full_row_reconciliation_rejects_negative_and_scalar_changes() -> None:
    saved = dict(
        turn_row_contributions_chips=[0.2, 0.3],
        river_row_contributions_chips=[0.1, 0.4],
        turn_contribution_chips=0.5,
        river_contribution_chips=0.5,
        exploitability_chips=1.0,
    )
    assert reconcile(saved, [0.3, 0.7], "TURN") == pytest.approx(0.0)
    with pytest.raises(ArithmeticError, match="accounting"):
        reconcile(saved, [-0.001, 1.001], "TURN")
    with pytest.raises(ArithmeticError, match="accounting"):
        reconcile(dict(saved, exploitability_chips=1.001), [0.3, 0.7], "TURN")


@pytest.mark.parametrize("change", ["missing", "altered", "extra"])
def test_parent_archive_guard_rejects_bad_members(tmp_path: Path, change: str) -> None:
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
        (folder / "unlisted").write_text("unlisted")
    with pytest.raises(ArithmeticError, match="archive"):
        verify_members(folder)


def test_all_parent_pins() -> None:
    for path, expected in PINS.items():
        assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == expected
    parent = json.loads(
        (ROOT / "results/pr146-candidate-ranked-trace/raw/raw-trace.json").read_bytes()
    )
    assert {name: len(rows) for name, rows in fixed_rows(parent).items()} == {
        "high_dry_oop_a": 3,
        "high_wet_ip_b": 32,
    }
