"""Check frozen learner math, paired readouts and strict compute admission."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import study_turn_dcfr_physical_transfer as stage  # noqa: E402
import turn_dcfr_physical_transfer.gate as gate  # noqa: E402
from known_turn_standard_dcfr.capture import (  # noqa: E402
    capture_path as capture_candidate,
)
from known_turn_standard_dcfr.capture import (  # noqa: E402
    replay_path as replay_candidate,
)
from known_turn_standard_dcfr.proof import fictional_math  # noqa: E402
from river_generalization.gate import require_archive  # noqa: E402
from turn_dcfr_physical_transfer.forecast import forecast  # noqa: E402
from turn_dcfr_physical_transfer.gate import (  # noqa: E402
    FAILED_PROOF_INITIAL,
    FIRST_REPAIR_FINGERPRINT,
    INITIAL_FINGERPRINT,
    INTERRUPTED_REPAIR_QUALIFICATION,
)
from turn_dcfr_physical_transfer.plan import (  # noqa: E402
    CANDIDATE,
    CONTROL,
    GAMES,
    LABELS,
    paths,
)
from turn_dcfr_physical_transfer.report import decision, paired  # noqa: E402
from turn_exact_transfer.capture import (  # noqa: E402
    capture_path as capture_control,
)
from turn_exact_transfer.capture import (  # noqa: E402
    replay_path as replay_control,
)
from turn_exact_transfer.learning import PathSpec  # noqa: E402

from poker_ai.evaluation.opponent_learning_contexts import software_context  # noqa: E402
from poker_ai.postflop.river_study import Deadline  # noqa: E402


def cases(candidate: float = 0.005) -> list[dict[str, object]]:
    """Synthetic complete grid; no real board, policy or score is opened."""
    result: list[dict[str, object]] = []
    for game in GAMES:
        for label in LABELS:
            for arm in (CONTROL, CANDIDATE):
                for readout in (
                    ("current", "linear_average")
                    if arm == CONTROL
                    else ("current", "average")
                ):
                    result.append(
                        dict(
                            game=game,
                            arm=arm,
                            seed=0,
                            work_label=label,
                            readout=readout,
                            actual_node_work=label + 12,
                            exploitability_fraction_initial_pot=(
                                candidate if arm == CANDIDATE else 0.015
                            ),
                            whole_coverage=1.0,
                            recall_violations=0,
                        )
                    )
    return result


def test_fictional_dcfr_update_is_independent_and_matched() -> None:
    proof = fictional_math()
    assert proof["status"] == "proof_passed"
    assert proof["regret_error"] <= 1e-12
    assert proof["average_error"] <= 1e-12
    assert proof["post_warm_error"] <= 1e-12
    assert proof["rng_equal"] is True


def test_both_frozen_capture_adapters_replay_one_fictional_game(tmp_path: Path) -> None:
    scoring = software_context(0).scoring["coarse"]
    summaries = []
    for index, (arm, capture, replay) in enumerate(
        (
            (CONTROL, capture_control, replay_control),
            (CANDIDATE, capture_candidate, replay_candidate),
        )
    ):
        folder = tmp_path / f"path{index:02d}"
        spec = PathSpec(index, "FICTIONAL_SIGNAL_GAME", arm)
        saved = capture(scoring, spec, folder, "0" * 64, (80, 240, 720), Deadline(30))
        assert replay(scoring, folder) == saved
        assert len(saved["captures"]) == 6
        summaries.append(saved)
    assert summaries[0]["final_work"] == summaries[1]["final_work"]
    assert summaries[0]["captures"][-1]["metadata"]["readout"] == "linear_average"
    assert summaries[1]["captures"][-1]["metadata"]["readout"] == "average"


def test_fictional_stage_writes_one_complete_proof_record(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Exercise the integration record that the initial capped proof failed to build."""
    monkeypatch.setattr(stage, "contract", lambda root: {})
    monkeypatch.setattr(stage, "clean_revision", lambda root: "FICTIONAL_HEAD")
    monkeypatch.setattr(stage, "source_fingerprint", lambda root: "0" * 64)
    monkeypatch.setattr(stage, "require_archive", lambda *args: {})
    monkeypatch.setattr(gate, "require_frozen", lambda *args: {})
    output = tmp_path / "fictional-proof"
    stage.run_stage("proof", ROOT, output)
    result = json.loads((output / "result.json").read_bytes())
    assert result["status"] == "completed"
    assert result["captures_per_arm"] == 6
    assert result["real_policy_opened"] is False
    assert result["regret_error"] <= 1e-12
    assert not (output / "failure.json").exists()


def test_initial_failed_proof_remains_a_published_ancestor() -> None:
    archive = require_archive(
        ROOT, ROOT / FAILED_PROOF_INITIAL, "failed_retained", INITIAL_FINGERPRINT
    )
    assert len(archive["files"]) == 34
    interrupted = require_archive(
        ROOT,
        ROOT / INTERRUPTED_REPAIR_QUALIFICATION,
        "failed_retained",
        FIRST_REPAIR_FINGERPRINT,
    )
    assert len(interrupted["files"]) == 6


def test_paired_readout_mapping_and_original_thresholds() -> None:
    grid = cases()
    contrast = paired(grid)
    assert len(contrast) == 24
    assert all(
        row["candidate_minus_control"] == pytest.approx(-0.01) for row in contrast
    )
    assert decision(grid)["classification"] == "positive"
    assert decision(cases(0.011))["classification"] == "negative"
    grid[-1]["actual_node_work"] = 99
    with pytest.raises(ArithmeticError, match="matched charged work"):
        paired(grid)


def profile_record(seconds: float = 30.0, rss: int = 100_000_000) -> dict[str, object]:
    """Build 24 complete fictional path summaries with three repeats each."""
    specs = paths()
    rows = [
        dict(
            index=index,
            repeat=index // len(specs),
            path=dict(
                index=specs[index % len(specs)].index,
                game=specs[index % len(specs)].game,
                arm=specs[index % len(specs)].arm,
                seed=0,
            ),
            captures=2,
            final_work=5_100_000,
            whole_path_seconds=seconds,
            worker_peak_rss_bytes=rss,
        )
        for index in range(len(specs) * 3)
    ]
    return dict(
        status="completed",
        worker_count=2,
        assignments=[list(range(0, 24, 2)), list(range(1, 24, 2))],
        seconds=300.0,
        workers=[
            dict(
                exitcode=0,
                messages=[dict(kind="done", summary=dict(summaries=rows[slot::2]))],
            )
            for slot in range(2)
        ],
    )


def test_complete_profile_requires_strict_forecast_and_memory() -> None:
    record = profile_record()
    result = forecast(record)
    assert result["status"] == "admitted"
    assert result["strict_bound_seconds"] < 7200
    assert forecast(profile_record(200.0))["status"] == "rejected"
    with pytest.raises(ArithmeticError, match="profile path"):
        forecast(profile_record(rss=1_500_000_000))
