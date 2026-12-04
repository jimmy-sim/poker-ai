"""Fictional saved-policy round trip for both fixed learner arms."""

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from dcfr_high_spr_accounting.capture import (  # noqa: E402
    capture_path as capture_control,
)
from dcfr_high_spr_accounting.capture import (  # noqa: E402
    replay_path as replay_control,
)
from high_spr_cubic_average_transfer.capture import (  # noqa: E402
    capture_path as capture_candidate,
)
from high_spr_cubic_average_transfer.capture import (  # noqa: E402
    replay_path as replay_candidate,
)
from high_spr_cubic_average_transfer.plan import CANDIDATE, CONTROL  # noqa: E402
from turn_exact_transfer.learning import PathSpec  # noqa: E402

from poker_ai.evaluation.opponent_learning_contexts import software_context  # noqa: E402
from poker_ai.postflop.controlled_checkpoints import read_snapshot  # noqa: E402
from poker_ai.postflop.river_study import Deadline  # noqa: E402


def test_fictional_capture_replays_and_preserves_current_path(tmp_path: Path) -> None:
    scoring = software_context(0).scoring["coarse"]
    binding = "a" * 64
    control = capture_control(
        scoring,
        PathSpec(0, "FICTIONAL_SIGNAL_GAME", CONTROL),
        tmp_path / "control",
        binding,
        (80, 240, 720),
        Deadline(10),
    )
    candidate = capture_candidate(
        scoring,
        PathSpec(1, "FICTIONAL_SIGNAL_GAME", CANDIDATE),
        tmp_path / "candidate",
        binding,
        (80, 240, 720),
        Deadline(10),
    )
    replay_control(scoring, tmp_path / "control")
    replay_candidate(scoring, tmp_path / "candidate")
    assert control["final_work"] == candidate["final_work"]
    assert len(control["captures"]) == len(candidate["captures"]) == 6
    for old, new in zip(control["captures"], candidate["captures"], strict=True):
        assert old["metadata"]["work_label"] == new["metadata"]["work_label"]
        assert old["metadata"]["readout"] == new["metadata"]["readout"]
        if old["metadata"]["readout"] == "current":
            a = read_snapshot(
                tmp_path / "control" / old["file"],
                scoring.partition,
                old["receipt"],
                old["metadata"],
            )
            b = read_snapshot(
                tmp_path / "candidate" / new["file"],
                scoring.partition,
                new["receipt"],
                new["metadata"],
            )
            np.testing.assert_array_equal(a, b)
