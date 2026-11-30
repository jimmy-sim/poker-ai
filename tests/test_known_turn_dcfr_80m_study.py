"""Tiny independent-path checks for both unchanged learner adapters."""

import sys
from pathlib import Path

from poker_ai.evaluation.opponent_learning_contexts import software_context
from poker_ai.postflop.river_study import Deadline

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from known_turn_dcfr_80m.plan import CANDIDATE, CONTROL  # noqa: E402
from known_turn_dcfr_80m.study import capture, replay  # noqa: E402
from turn_exact_transfer.learning import PathSpec  # noqa: E402


def test_tiny_both_arms_capture_and_replay(tmp_path: Path) -> None:
    """Both fresh full-pass paths save and replay legal toy policies."""
    scoring = software_context(0).scoring["coarse"]
    for index, arm in enumerate((CONTROL, CANDIDATE)):
        spec = PathSpec(index, "FICTIONAL_SIGNAL_GAME", arm)
        folder = tmp_path / f"path{index:02d}"
        saved = capture(scoring, spec, folder, "0" * 64, (80, 240, 720), Deadline(30))
        replayed = replay(scoring, spec, folder)
        assert saved["path"] == replayed["path"]
        assert len(saved["captures"]) == 6
        assert saved["final_work"] >= 720
        assert all(row["metadata"]["seed"] == 0 for row in saved["captures"])
