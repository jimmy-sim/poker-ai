"""Capped forecast, archive corruption and exact policy attribution guards."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from medium_fixed_opponent_transfer.archive import manifest  # noqa: E402
from medium_fixed_opponent_transfer.classify import classify  # noqa: E402
from medium_fixed_opponent_transfer.forecast import own_forecast  # noqa: E402
from medium_fixed_opponent_transfer.native import independent_forward  # noqa: E402
from medium_fixed_opponent_transfer.plan import paths  # noqa: E402
from medium_fixed_opponent_transfer.returns import STYLES  # noqa: E402
from river_generalization.gate import require_archive  # noqa: E402


def _profile(seconds: float) -> dict[str, Any]:
    order = (0, 2, 1, 3, 4, 6, 5, 7)
    specs = paths()
    workers = []
    for slot in (0, 1):
        summaries = []
        for index in range(slot, 24, 2):
            spec = specs[order[index % 8]]
            summaries.append(
                dict(
                    index=index,
                    repeat=index // 8,
                    path=dict(index=spec.index, game=spec.game, arm=spec.arm, seed=0),
                    captures=2,
                    whole_path_seconds=seconds,
                    final_work=5_000_000,
                    worker_peak_rss_bytes=100_000_000,
                )
            )
        workers.append(
            dict(
                exitcode=0,
                messages=[dict(kind="done", summary=dict(summaries=summaries))],
            )
        )
    return dict(
        status="completed",
        worker_count=2,
        assignments=[list(range(0, 24, 2)), list(range(1, 24, 2))],
        seconds=100,
        workers=workers,
    )


def test_forecast_uses_exact_four_path_worker_sums() -> None:
    admitted = own_forecast(_profile(5))
    assert admitted["worker_sums_seconds"] == [320, 320]
    assert admitted["strict_bound_seconds"] == 1840
    assert admitted["status"] == "admitted"
    assert own_forecast(_profile(60))["status"] == "rejected"


def test_forecast_rejects_missing_or_duplicate_path() -> None:
    row = _profile(5)
    row["workers"][0]["messages"][0]["summary"]["summaries"].pop()
    with pytest.raises(ArithmeticError):
        own_forecast(row)


def test_archive_manifest_refuses_corrupted_or_repeated_package(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        "medium_fixed_opponent_transfer.archive.source_fingerprint",
        lambda _root: "a" * 64,
    )
    folder = tmp_path / "stage"
    folder.mkdir()
    (folder / "result.json").write_text(json.dumps({"status": "completed"}))
    row = manifest(tmp_path, folder, "proof_passed")
    assert row["files"][0]["file"] == "result.json"
    assert row["files"][0]["bytes"] == (folder / "result.json").stat().st_size
    with pytest.raises(ArithmeticError):
        manifest(tmp_path, folder, "proof_passed")

    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    subprocess.run(["git", "add", "stage"], cwd=tmp_path, check=True)
    subprocess.run(
        [
            "git",
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.invalid",
            "commit",
            "-qm",
            "retain fixture",
        ],
        cwd=tmp_path,
        check=True,
    )
    require_archive(tmp_path, folder, "proof_passed", "a" * 64)
    (folder / "result.json").write_text("altered")
    with pytest.raises(ArithmeticError, match="member changed"):
        require_archive(tmp_path, folder, "proof_passed", "a" * 64)


def test_frozen_style_list_includes_all_three_separately() -> None:
    assert STYLES == ("passive", "pressure", "uniform")


def test_frozen_classification_retains_every_cell(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from medium_fixed_opponent_transfer.plan import GAMES

    monkeypatch.setattr(
        "medium_fixed_opponent_transfer.classify.source_fingerprint",
        lambda _root: "a" * 64,
    )
    monkeypatch.setattr(
        "medium_fixed_opponent_transfer.classify.require_own",
        lambda _root, _binding: None,
    )
    monkeypatch.setattr(
        "medium_fixed_opponent_transfer.classify.score_row",
        lambda _root, _index, arm: dict(
            exploitability_pots=0.009 if arm else 0.011,
            whole_coverage=1.0,
            recall_violations=0,
        ),
    )
    folder = tmp_path / "results/medium-fixed-opponent-transfer/returns"
    folder.mkdir(parents=True)
    (folder / "result.json").write_text(
        json.dumps(dict(status="completed", rows=[{}] * 4))
    )
    for name in GAMES:
        (folder / f"{name}.json").write_text(
            json.dumps(
                dict(
                    game=name,
                    opponents=[
                        dict(
                            opponent=style,
                            signed_chips=0,
                            candidate_chips=0.72,
                            difference_chips=0.72,
                        )
                        for style in STYLES
                    ],
                )
            )
        )
    result = classify(tmp_path)
    assert result["status"] == "positive"
    assert len(result["cells"]) == 12
    assert result["equal_weight_mean_difference_pots"] == pytest.approx(0.02)
    changed = json.loads((folder / f"{GAMES[0]}.json").read_text())
    changed["opponents"][0]["difference_chips"] = -0.4
    (folder / f"{GAMES[0]}.json").write_text(json.dumps(changed))
    failed = classify(tmp_path)
    assert failed["status"] == "negative"
    assert len(failed["cells"]) == 12


def test_separate_forward_sum_matches_backward_and_rejects_bad_policy() -> None:
    from poker_ai.postflop.game import load_spot
    from poker_ai.postflop.tree import SpotTree

    tree = SpotTree.build(load_spot(ROOT / "configs/learning-spots/dev_low_oop.json"))
    policy = tree.uniform()
    assert abs(independent_forward(tree, policy) + tree.values(policy)[0]) < 1e-9
    bad = ((2.0,) * len(policy[0]), *policy[1:])
    with pytest.raises(ValueError):
        independent_forward(tree, bad)
