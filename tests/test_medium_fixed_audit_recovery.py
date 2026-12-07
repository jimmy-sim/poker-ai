"""Analytic and corruption checks for the isolated saved-policy audit."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import pytest

from poker_ai.postflop.tree import Policy, SpotTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from medium_fixed_audit_recovery import package as stage_package  # noqa: E402
from medium_fixed_audit_recovery import run as stage_run  # noqa: E402
from medium_fixed_audit_recovery.archive import (  # noqa: E402
    expected_hash,
    original_file,
)
from medium_fixed_audit_recovery.audit import independent_forward  # noqa: E402
from medium_fixed_audit_recovery.forecast import decision  # noqa: E402
from medium_fixed_audit_recovery.plan import (  # noqa: E402
    ARMS,
    GAMES,
    POT_CHIPS,
    STYLES,
    final_snapshot_path,
    manifest_entries,
    original_input_paths,
)
from medium_fixed_audit_recovery.summary import reconcile  # noqa: E402


class _ToyTree:
    """Two-terminal seat-0 payoff tree with an explicit seat-1 ledger."""

    def __init__(self, *, bad_ledger: bool = False, chance: bool = False) -> None:
        self.states = (
            SimpleNamespace(terminal=False, chance=chance, dealer=None, payoff=0),
            SimpleNamespace(
                terminal=True,
                chance=False,
                dealer=SimpleNamespace(net_payoffs=(-4, 4 if not bad_ledger else 5)),
                payoff=-4,
            ),
            SimpleNamespace(
                terminal=True,
                chance=False,
                dealer=SimpleNamespace(net_payoffs=(2, -2)),
                payoff=2,
            ),
        )
        self.children = ((1, 2), (), ())
        self.chance_probabilities = ((0.25, 0.75) if chance else (), (), ())
        self.information = (0, -1, -1)

    def validate_policy(self, policy: Policy) -> None:
        if len(policy) != 1:
            raise ArithmeticError("policy row missing")


def test_independent_forward_sign_and_mass() -> None:
    policy: Policy = ((0.25, 0.75),)
    assert independent_forward(cast(SpotTree, _ToyTree()), policy) == -0.5
    assert independent_forward(cast(SpotTree, _ToyTree(chance=True)), policy) == -0.5


def test_independent_forward_rejects_bad_ledger_and_probabilities() -> None:
    tree = cast(SpotTree, _ToyTree(bad_ledger=True))
    with pytest.raises(ArithmeticError, match="zero-sum"):
        independent_forward(tree, ((0.25, 0.75),))
    tree = cast(SpotTree, _ToyTree())
    with pytest.raises(ArithmeticError, match="illegal edge"):
        independent_forward(tree, ((-0.1, 1.1),))
    with pytest.raises(ArithmeticError, match="illegal edge"):
        independent_forward(tree, ((0.2, 0.7),))
    with pytest.raises(ArithmeticError, match="missing"):
        independent_forward(tree, ())


def test_fixed_inventory_and_final_readout_paths() -> None:
    names = original_input_paths()
    assert len(names) == len(set(names)) == 32
    assert final_snapshot_path(0).endswith("path00/80000000-linear_average.json.gz")
    assert final_snapshot_path(7).endswith("path07/80000000-average.json.gz")
    with pytest.raises(ValueError, match="outside"):
        final_snapshot_path(8)
    with pytest.raises(ValueError, match="outside"):
        original_file(ROOT, "results/other-policy.json")


def test_original_manifest_rejects_duplicate_and_unsafe_paths() -> None:
    sha = "0" * 64
    assert manifest_entries(
        b'{"files":[{"file":"x","sha256":"' + sha.encode() + b'"}]}'
    ) == {"x": sha}
    with pytest.raises(ArithmeticError, match="duplicate"):
        manifest_entries(
            b'{"files":[{"file":"x","sha256":"'
            + sha.encode()
            + b'"},{"file":"x","sha256":"'
            + sha.encode()
            + b'"}]}'
        )
    with pytest.raises(ArithmeticError, match="unsafe"):
        manifest_entries(
            b'{"files":[{"file":"../x","sha256":"' + sha.encode() + b'"}]}'
        )


def test_input_hashes_reject_altered_records() -> None:
    raw = b"fixed policy bytes"
    sha = hashlib.sha256(raw).hexdigest()
    name = "results/medium-fixed-opponent-transfer/own/study/path00/summary.json"
    own = {"study/path00/summary.json": sha}
    assert expected_hash(name, raw, own, {}, {}) == sha
    with pytest.raises(ArithmeticError, match="hash changed"):
        expected_hash(name, raw + b"!", own, {}, {})
    with pytest.raises(ArithmeticError, match="hash changed"):
        expected_hash(name, raw, {}, {}, {})


def _profile(seconds: float) -> dict[str, Any]:
    return {
        "status": "completed",
        "no_score_or_reference": True,
        "whole_seconds": 100.0,
        "parent_peak_rss_bytes": 100_000_000,
        "rows": [
            {
                "index": index,
                "game": GAMES[index // 2],
                "load_seconds": seconds,
                "peak_rss_bytes": 200_000_000,
            }
            for index in range(8)
        ],
    }


def test_strict_forecast_and_missing_profile() -> None:
    assert decision(_profile(10.0))["strict_bound_seconds"] == 760.0
    assert decision(_profile(10.0))["status"] == "admitted"
    assert decision(_profile(20.0))["status"] == "rejected"
    bad = _profile(10.0)
    bad["rows"][2]["game"] = "changed"
    with pytest.raises(ArithmeticError, match="misordered"):
        decision(bad)
    missing = _profile(10.0)
    missing["rows"].pop()
    with pytest.raises(ArithmeticError, match="complete"):
        decision(missing)


def _fictional_audit() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Eight fixed arms and twelve paired cells with hand-checkable chips."""
    arms: list[dict[str, Any]] = []
    cells: list[dict[str, Any]] = []
    for index in range(8):
        game = GAMES[index // 2]
        value = 2.0 if index % 2 else 1.0
        arms.append(
            {
                "status": "completed",
                "index": index,
                "game": game,
                "arm": ARMS[index % 2],
                "seconds": 5.0,
                "peak_rss_bytes": 100_000_000,
                "rows": [
                    {
                        "opponent": style,
                        "forward_chips": value,
                        "native_max_error_chips": 0.0,
                    }
                    for style in STYLES
                ],
            }
        )
    for game in GAMES:
        for style in STYLES:
            cells.append(
                {
                    "game": game,
                    "opponent": style,
                    "signed_chips": 1.0,
                    "candidate_chips": 2.0,
                    "difference_chips": 1.0,
                    "difference_initial_pots": 1.0 / POT_CHIPS,
                }
            )
    return arms, {
        "initial_pot_chips": POT_CHIPS,
        "cells": cells,
        "equal_weight_mean_difference_pots": 1.0 / POT_CHIPS,
    }


def test_reconcile_complete_fixed_grid_and_equal_policies() -> None:
    arms, published = _fictional_audit()
    result = reconcile(arms, published)
    assert len(result["cells"]) == 12
    assert result["equal_weight_mean_difference_pots"] == 1.0 / POT_CHIPS
    for arm in arms[1::2]:
        for row in arm["rows"]:
            row["forward_chips"] = 1.0
    for cell in published["cells"]:
        cell["candidate_chips"] = 1.0
        cell["difference_chips"] = 0.0
        cell["difference_initial_pots"] = 0.0
    published["equal_weight_mean_difference_pots"] = 0.0
    assert reconcile(arms, published)["equal_weight_mean_difference_pots"] == 0.0


def test_reconcile_rejects_missing_unreachable_and_changed_results() -> None:
    arms, published = _fictional_audit()
    with pytest.raises(ArithmeticError, match="complete"):
        reconcile(arms[:-1], published)
    arms[3]["rows"][1]["forward_chips"] += 0.01
    with pytest.raises(ArithmeticError, match="mismatch"):
        reconcile(arms, published)
    arms, published = _fictional_audit()
    arms[2]["rows"].pop()
    with pytest.raises(ArithmeticError, match="uncapped"):
        reconcile(arms, published)


def test_capped_child_records_success_and_timeout(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    script = tmp_path / "fake.py"
    script.write_text("print('fictional child complete')\n")
    monkeypatch.setattr(stage_run, "ROOT", tmp_path)
    monkeypatch.setattr(stage_run, "CLI", script)
    monkeypatch.setattr(stage_run, "clean_head", lambda _root: "fictional-source")
    monkeypatch.setattr(
        stage_run.subprocess,
        "run",
        lambda *_args, **_kwargs: SimpleNamespace(returncode=1, stdout=""),
    )
    logs = tmp_path / "logs"
    logs.mkdir()
    result = stage_run.child(
        "proof", None, tmp_path / "output", logs, timeout_seconds=5
    )
    assert result["status"] == "finished"
    assert result["returncode"] == 0
    assert "fictional child complete" in (logs / "proof.log").read_text()
    script.write_text("import time;time.sleep(2)\n")
    with pytest.raises(TimeoutError, match="wall cap"):
        stage_run.child(
            "profile-arm", 0, tmp_path / "unused", logs, timeout_seconds=0.05
        )
    retained = json.loads((logs / "profile-arm-00-finished.json").read_text())
    assert retained["status"] == "failed_retained"


def test_profile_parent_reconciles_eight_unscored_rows(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(stage_run, "ROOT", tmp_path)
    monkeypatch.setattr(stage_run, "clean_head", lambda _root: "fictional-source")
    monkeypatch.setattr(stage_run, "require_source", lambda _root: "fingerprint")
    monkeypatch.setattr(stage_run, "require_input", lambda _root: {})
    monkeypatch.setattr(stage_run, "require_stage", lambda *_args: None)
    monkeypatch.setattr(stage_run, "peak_rss_bytes", lambda: 100_000_000)

    def fake_child(
        _stage: str,
        index: int | None,
        output: Path,
        _logs: Path,
        *,
        timeout_seconds: float,
    ) -> dict[str, Any]:
        assert index is not None and timeout_seconds > 0
        output.mkdir()
        (output / "result.json").write_text(
            json.dumps(
                {
                    "index": index,
                    "game": GAMES[index // 2],
                    "load_seconds": 0.1,
                    "peak_rss_bytes": 100_000_000,
                    "no_score_or_reference": True,
                }
            )
        )
        return {}

    monkeypatch.setattr(stage_run, "child", fake_child)
    output = tmp_path / "profile"
    stage_run.run_profile(output, tmp_path / "logs")
    result = json.loads((output / "result.json").read_text())
    assert len(result["rows"]) == 8
    assert result["source_fingerprint"] == "fingerprint"
    assert result["no_score_or_reference"]


def test_audit_parent_uses_one_child_per_fixed_arm(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(stage_run, "ROOT", tmp_path)
    monkeypatch.setattr(stage_run, "clean_head", lambda _root: "fictional-source")
    monkeypatch.setattr(stage_run, "require_admission", lambda _root: "fingerprint")
    monkeypatch.setattr(stage_run, "peak_rss_bytes", lambda: 100_000_000)
    visited: list[int] = []
    assembled: list[tuple[Path, Path]] = []

    def fake_child(
        stage: str,
        index: int | None,
        _output: Path,
        _logs: Path,
        *,
        timeout_seconds: float,
    ) -> dict[str, Any]:
        assert stage == "audit-arm"
        assert index is not None and timeout_seconds <= 90
        visited.append(index)
        return {}

    monkeypatch.setattr(stage_run, "child", fake_child)
    monkeypatch.setattr(
        stage_run,
        "assemble",
        lambda root, output, **_kwargs: assembled.append((root, output)),
    )
    output = tmp_path / "audit"
    stage_run.run_audit(output, tmp_path / "logs")
    assert visited == list(range(8))
    assert assembled == [(tmp_path, output)]


def test_source_receipt_requires_all_five_passing_logs(tmp_path: Path) -> None:
    durable = tmp_path / "durable"
    durable.mkdir()
    (durable / "qualification-operator.json").write_text(
        json.dumps({"status": "passed", "head": "fixed-head"})
    )
    for role in ("base311", "base312", "optional311", "optional312", "hooks"):
        raw = f"{role} passed\n".encode()
        (durable / f"{role}.log").write_bytes(raw)
        (durable / f"{role}.json").write_text(
            json.dumps(
                {
                    "status": "passed",
                    "head": "fixed-head",
                    "log_sha256": hashlib.sha256(raw).hexdigest(),
                }
            )
        )
    (durable / "hooks.log").write_text("altered")
    with pytest.raises(ArithmeticError, match="log changed"):
        stage_package.verify_source_qualification(durable, "fixed-head")


def test_real_entry_rejects_wrong_input_destination(tmp_path: Path) -> None:
    """Exercise the actual direct-launch path without copying any real input."""
    command = [
        sys.executable,
        str(ROOT / "scripts/medium_fixed_audit_recovery/cli.py"),
        "input",
        "--output",
        str(tmp_path / "wrong"),
    ]
    completed = subprocess.run(command, capture_output=True, text=True, check=False)
    assert completed.returncode == 2
    assert "fixed repository input folder" in completed.stderr
    assert not (tmp_path / "wrong").exists()
