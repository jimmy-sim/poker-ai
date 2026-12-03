"""Fictional capture/replay and unchanged current-policy path checks."""

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from high_spr_dcfr_linear_average.capture import (  # noqa: E402
    capture_path,
    replay_path,
)
from known_turn_standard_dcfr.capture import (  # noqa: E402
    capture_path as historical_capture,
)
from turn_exact_transfer.learning import PathSpec  # noqa: E402

from poker_ai.evaluation.opponent_learning_contexts import software_context  # noqa: E402
from poker_ai.postflop.controlled_checkpoints import read_snapshot  # noqa: E402
from poker_ai.postflop.river_study import Deadline  # noqa: E402


def test_fictional_capture_replay_and_current_policy_parity(tmp_path: Path) -> None:
    scoring = software_context(0).scoring["coarse"]
    labels = (80, 240, 720)
    candidate_dir = tmp_path / "gamma1"
    control_dir = tmp_path / "gamma2"
    candidate = capture_path(
        scoring,
        PathSpec(0, "FICTIONAL_SIGNAL_GAME", "gamma_one"),
        candidate_dir,
        "a" * 64,
        labels,
        Deadline(180),
    )
    control = historical_capture(
        scoring,
        PathSpec(1, "FICTIONAL_SIGNAL_GAME", "gamma_two"),
        control_dir,
        "b" * 64,
        labels,
        Deadline(180),
    )
    assert replay_path(scoring, candidate_dir) == candidate
    assert len(candidate["captures"]) == len(control["captures"]) == 6
    tree = scoring.partition
    for new, old in zip(candidate["captures"], control["captures"], strict=True):
        assert new["metadata"]["work_label"] == old["metadata"]["work_label"]
        assert new["metadata"]["total_work"] == old["metadata"]["total_work"]
        if new["metadata"]["readout"] != "current":
            continue
        fresh = read_snapshot(
            candidate_dir / new["file"], tree, new["receipt"], new["metadata"]
        )
        saved = read_snapshot(
            control_dir / old["file"], tree, old["receipt"], old["metadata"]
        )
        np.testing.assert_array_equal(fresh, saved)
    with pytest.raises(FileExistsError):
        capture_path(
            scoring,
            PathSpec(0, "FICTIONAL_SIGNAL_GAME", "gamma_one"),
            candidate_dir,
            "a" * 64,
            (80,),
            Deadline(180),
        )


def test_interrupted_fictional_path_retains_failure(tmp_path: Path) -> None:
    scoring = software_context(0).scoring["coarse"]
    folder = tmp_path / "interrupted"
    with pytest.raises(TimeoutError):
        capture_path(
            scoring,
            PathSpec(0, "FICTIONAL_SIGNAL_GAME", "gamma_one"),
            folder,
            "a" * 64,
            (80, 240),
            Deadline(0),
        )
    assert not (folder / "summary.json").exists()
    events = (folder / "events.jsonl").read_text()
    assert '"kind": "started"' in events
    assert '"kind": "failed_retained"' in events
