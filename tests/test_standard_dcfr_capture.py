"""Fictional capture, interruption and source-binding checks for DCFR."""

import sys
from pathlib import Path

import pytest
from numpy.random import PCG64, Generator

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from known_turn_standard_dcfr.capture import capture_path, replay_path  # noqa: E402
from known_turn_standard_dcfr.learning import observe, train  # noqa: E402
from known_turn_standard_dcfr.plan import ARM  # noqa: E402
from known_turn_standard_dcfr.proof import fictional_math  # noqa: E402
from turn_exact_transfer.learning import PathSpec  # noqa: E402

from poker_ai.evaluation.opponent_learning_contexts import software_context  # noqa: E402
from poker_ai.postflop.controlled_training import (  # noqa: E402
    ControlledTrainer,
    Rules,
)
from poker_ai.postflop.river_study import Deadline  # noqa: E402


def test_fictional_proof_and_capture_replay(tmp_path: Path) -> None:
    result = fictional_math()
    assert result["status"] == "proof_passed"
    assert result["regret_error"] <= 1e-12
    assert result["average_error"] <= 1e-12
    assert result["real_policy_opened"] is False
    scoring = software_context(0).scoring["coarse"]
    folder = tmp_path / "path00"
    summary = capture_path(
        scoring,
        PathSpec(0, "FICTIONAL_SIGNAL_GAME", ARM),
        folder,
        "a" * 64,
        (80, 240, 720),
        Deadline(180),
    )
    assert replay_path(scoring, folder) == summary
    assert len(summary["captures"]) == 6
    assert (
        sum(
            '"readout": "post_warm_average_mass"' in line
            for line in (folder / "events.jsonl").read_text().splitlines()
        )
        == 3
    )
    assert {row["metadata"]["readout"] for row in summary["captures"]} == {
        "current",
        "average",
    }
    with pytest.raises(FileExistsError):
        capture_path(
            scoring,
            PathSpec(0, "FICTIONAL_SIGNAL_GAME", ARM),
            folder,
            "a" * 64,
            (80,),
            Deadline(180),
        )


def test_old_rules_rejected_and_rng_unchanged() -> None:
    tree = software_context(0).scoring["coarse"].partition
    old = ControlledTrainer(
        tree,
        Generator(PCG64(0)),
        traversal="full",
        rules=Rules("signed", "linear", "linear"),
        average_phase="opponent_pass",
        average_mass="chance_own_reach",
    )
    old.initialize_exact()
    with pytest.raises(ValueError, match="standard-DCFR"):
        observe(old, (80,), lambda *_: None, Deadline(180))
    solver = train(tree, (80, 240, 720), Deadline(180), lambda *_: None)
    assert solver.nodes_visited >= 720
    assert solver.rng.bit_generator.state == Generator(PCG64(0)).bit_generator.state


def test_interrupted_fictional_path_retains_failure(tmp_path: Path) -> None:
    scoring = software_context(0).scoring["coarse"]
    folder = tmp_path / "interrupted"
    with pytest.raises(TimeoutError):
        capture_path(
            scoring,
            PathSpec(0, "FICTIONAL_SIGNAL_GAME", ARM),
            folder,
            "a" * 64,
            (80, 240, 720),
            Deadline(0),
        )
    assert not (folder / "summary.json").exists()
    events = (folder / "events.jsonl").read_text()
    assert '"kind": "started"' in events
    assert '"kind": "failed_retained"' in events
