"""Independent capture-only accounting and fictional replay invariants."""

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from dcfr_high_spr_accounting.accounting import project_and_check  # noqa: E402
from dcfr_high_spr_accounting.capture import (  # noqa: E402
    capture_path,
    replay_path,
)
from turn_exact_transfer.learning import PathSpec  # noqa: E402

from poker_ai.evaluation.opponent_learning_contexts import software_context  # noqa: E402
from poker_ai.postflop.river_study import Deadline  # noqa: E402


def test_projection_retains_original_policy_and_original_guard() -> None:
    tree = software_context(0).scoring["coarse"].partition
    legal = tree.legal > 0
    warm = np.where(legal, 1000.0, 0.0)
    post = np.where(legal, 1000.0, 0.0)
    iteration = 6669
    running = warm * (2 / (iteration + 1)) ** 2 + post
    row, action = np.argwhere(legal)[0]
    running[row, action] += 2e-12
    saved = tree.normalize(running)
    before = running.copy()
    projected, record = project_and_check(tree, warm, running, post, iteration, saved)
    np.testing.assert_array_equal(running, before)
    assert record["historical_over_original_guard"] == 1
    assert record["projected_over_original_guard"] == 0
    assert record["saved_policy_max_absolute_difference"] < 1e-12
    assert not np.array_equal(projected, running)


def test_projection_rejects_policy_change_and_invalid_mass() -> None:
    tree = software_context(0).scoring["coarse"].partition
    legal = tree.legal > 0
    warm = np.where(legal, 1.0, 0.0)
    post = np.where(legal, 1.0, 0.0)
    running = warm * (2 / 3) ** 2 + post
    changed = running.copy()
    row, action = np.argwhere(legal)[0]
    changed[row, action] += 0.1
    with pytest.raises(ArithmeticError, match="differs"):
        project_and_check(tree, warm, changed, post, 2, tree.normalize(changed))
    bad = running.copy()
    bad[row, action] = -1
    with pytest.raises(ArithmeticError, match="negative"):
        project_and_check(tree, warm, bad, post, 2, tree.normalize(running))


def test_fictional_capture_replay_retains_original_and_projected_mass(
    tmp_path: Path,
) -> None:
    scoring = software_context(0).scoring["coarse"]
    folder = tmp_path / "path"
    summary = capture_path(
        scoring,
        PathSpec(
            0, "FICTIONAL_SIGNAL_GAME", "historical_dcfr_isolated_accounting_candidate"
        ),
        folder,
        "a" * 64,
        (80, 240, 720),
        Deadline(180),
    )
    assert replay_path(scoring, folder) == summary
    assert len(summary["captures"]) == 6
    assert (
        sum(
            '"readout": "projected_average_mass"' in line
            for line in (folder / "events.jsonl").read_text().splitlines()
        )
        == 3
    )
    with pytest.raises(FileExistsError):
        capture_path(
            scoring,
            PathSpec(
                0,
                "FICTIONAL_SIGNAL_GAME",
                "historical_dcfr_isolated_accounting_candidate",
            ),
            folder,
            "a" * 64,
            (80,),
            Deadline(180),
        )


def test_interrupted_fictional_path_retains_failure(tmp_path: Path) -> None:
    folder = tmp_path / "interrupted"
    with pytest.raises(TimeoutError):
        capture_path(
            software_context(0).scoring["coarse"],
            PathSpec(
                0,
                "FICTIONAL_SIGNAL_GAME",
                "historical_dcfr_isolated_accounting_candidate",
            ),
            folder,
            "a" * 64,
            (80,),
            Deadline(0),
        )
    assert not (folder / "summary.json").exists()
    assert '"kind": "failed_retained"' in (folder / "events.jsonl").read_text()
