"""Synthetic archive and fixed-report gates for PR #152."""

import hashlib
import json
from pathlib import Path
from typing import Any

import pytest
from high_spr_river_loss_redistribution.plan import verify_manifest
from high_spr_splice_turn_loss.plan import GAMES, WORK_LABELS
from high_spr_splice_turn_loss.report import decision
from high_spr_splice_turn_loss.trace import _gains


def test_published_layout_rejects_missing_and_altered_members(tmp_path: Path) -> None:
    archive = tmp_path / "own"
    archive.mkdir()
    member = archive / "policy.json.gz"
    member.write_bytes(b"fictional-policy")
    manifest = archive / "manifest.json"
    manifest.write_text(
        json.dumps(
            {
                "status": "own_published",
                "files": [
                    {
                        "file": member.name,
                        "bytes": len(member.read_bytes()),
                        "sha256": hashlib.sha256(member.read_bytes()).hexdigest(),
                    }
                ],
            }
        )
    )
    digest = hashlib.sha256(manifest.read_bytes()).hexdigest()
    verify_manifest(archive, digest, "own_published")
    member.write_bytes(b"altered-policy")
    with pytest.raises(ArithmeticError):
        verify_manifest(archive, digest, "own_published")
    member.unlink()
    with pytest.raises(ArithmeticError):
        verify_manifest(archive, digest, "own_published")


def _fictional_raw(concentration: str = "top_three_concentrated") -> dict[str, Any]:
    cases = []
    for game in GAMES:
        for work in WORK_LABELS:
            cases.append(
                dict(
                    game=game,
                    work_label=work,
                    max_reconciliation_error_chips=0.0,
                    ranking=dict(
                        turn_rows=40 if game == GAMES[0] else 20,
                        selected_ids=[71] if game == GAMES[0] else [2],
                        concentration=concentration,
                        net_chips=0.3,
                        top3_positive_share=0.7,
                        top10_positive_share=1.0,
                    ),
                    gamma_two_exploitability_chips=0.1,
                    gamma_one_exploitability_chips=0.2,
                    splice_exploitability_chips=0.4,
                    splice_river_chips=0.1,
                )
            )
    observations = [
        dict(game=game, arm=arm, work_label=work, exact_info=info)
        for game in GAMES
        for info in ((71, 0, 6730) if game == GAMES[0] else (2,))
        for arm in ("gamma2_control", "dcfr_1p5_0_1_linear_average", "street_splice")
        for work in WORK_LABELS
    ]
    gains_by_arm = {
        "gamma2_control": 0.1,
        "dcfr_1p5_0_1_linear_average": 0.2,
        "street_splice": 0.4,
    }
    readouts = [
        dict(
            game=game,
            arm=arm,
            work_label=work,
            best_reply_gains_chips=[gains_by_arm[arm]] * 2,
        )
        for game in GAMES
        for arm in ("gamma2_control", "dcfr_1p5_0_1_linear_average", "street_splice")
        for work in WORK_LABELS
    ]
    return dict(
        status="completed_read_only",
        cases=cases,
        observations=observations,
        policy_readouts=readouts,
    )


def test_fixed_report_classifies_and_rejects_missing_observation() -> None:
    raw = _fictional_raw()
    assert decision(raw)["classification"] == "top_three_concentrated"
    raw["observations"].pop()
    with pytest.raises(ArithmeticError):
        decision(raw)


def test_fixed_report_rejects_missing_or_changed_seat_gain() -> None:
    raw = _fictional_raw()
    raw["policy_readouts"].pop()
    with pytest.raises(ArithmeticError):
        decision(raw)
    raw = _fictional_raw()
    raw["policy_readouts"][0]["best_reply_gains_chips"][0] = 0.9
    with pytest.raises(ArithmeticError):
        decision(raw)


def test_zero_gross_stays_inconclusive() -> None:
    assert decision(_fictional_raw("none"))["classification"] == "inconclusive"


def test_fictional_seat_gains_reconcile_and_reject_target_swap() -> None:
    score = {
        "responses": [
            {"target": 0, "baseline_value_chips": 1.0, "exact_reply_value_chips": 1.1},
            {
                "target": 1,
                "baseline_value_chips": -1.0,
                "exact_reply_value_chips": -0.7,
            },
        ]
    }
    assert _gains(score, 0.2) == pytest.approx([0.1, 0.3])
    with pytest.raises(ArithmeticError):
        _gains(score, 0.1)
    score["responses"][0]["target"] = 1
    with pytest.raises(ArithmeticError):
        _gains(score, 0.2)
