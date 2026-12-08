"""Independent audit arithmetic, admission and child import identity fixtures."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from medium_dcfr_new_cohort.native_forecast import decision  # noqa: E402
from medium_dcfr_new_cohort.native_preflight import check_runtime  # noqa: E402
from medium_dcfr_new_cohort.native_summary import reconcile  # noqa: E402
from medium_dcfr_new_cohort.plan import GAMES, paths  # noqa: E402
from medium_dcfr_new_cohort.returns import STYLES  # noqa: E402


def _profile(seconds: float) -> dict[str, Any]:
    return {
        "status": "completed",
        "no_score_or_reference": True,
        "whole_seconds": 80,
        "parent_peak_rss_bytes": 100_000_000,
        "rows": [
            {
                "index": i,
                "game": GAMES[i // 2],
                "load_seconds": seconds,
                "peak_rss_bytes": 100_000_000,
            }
            for i in range(8)
        ],
    }


def test_native_admission_uses_all_eight_score_blind_children() -> None:
    assert decision(_profile(2))["strict_bound_seconds"] == 632
    assert decision(_profile(2))["status"] == "admitted"
    assert decision(_profile(30))["status"] == "rejected"
    malformed = _profile(2)
    malformed["rows"].pop()
    with pytest.raises(ArithmeticError, match="complete capped"):
        decision(malformed)


def _paired() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    arms = []
    cells = []
    for i in range(8):
        chips = 1.0 if i % 2 == 0 else 1.36
        arms.append(
            {
                "status": "completed",
                "index": i,
                "game": GAMES[i // 2],
                "arm": paths()[i].arm,
                "seconds": 2.0,
                "peak_rss_bytes": 100_000_000,
                "initial_pot_chips": 36,
                "child_identity": {"source_import": "fixture"},
                "rows": [
                    {
                        "game": GAMES[i // 2],
                        "opponent": style,
                        "forward_chips": chips,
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
                    "candidate_chips": 1.36,
                    "difference_chips": 0.36,
                    "difference_pots": 0.01,
                }
            )
    return arms, {
        "status": "positive",
        "cells": cells,
        "equal_weight_mean_difference_pots": 0.01,
    }


def test_native_reconciliation_checks_every_root_and_mean() -> None:
    arms, published = _paired()
    result = reconcile(arms, published)
    assert result["status"] == "independently_corroborated"
    assert len(result["cells"]) == 12
    assert result["equal_weight_mean_difference_pots"] == pytest.approx(0.01)
    arms[1]["rows"][0]["forward_chips"] = 1.37
    with pytest.raises(ArithmeticError, match="root or scalar"):
        reconcile(arms, published)
    arms, published = _paired()
    published["equal_weight_mean_difference_pots"] = 0.02
    with pytest.raises(ArithmeticError, match="mean"):
        reconcile(arms, published)


def test_child_preflight_rejects_wrong_source_import(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import poker_ai

    wrong = tmp_path / "wrong.py"
    wrong.write_text("wrong")
    monkeypatch.setattr(poker_ai, "__file__", str(wrong))
    monkeypatch.setattr(
        "medium_dcfr_new_cohort.native_preflight.import_module",
        lambda _: SimpleNamespace(__file__=str(wrong)),
    )
    with pytest.raises(ArithmeticError, match="source or executable"):
        check_runtime(ROOT)


def test_child_preflight_real_optional_runtime() -> None:
    pytest.importorskip("pyspiel", reason="OpenSpiel belongs to the optional suite")
    if sys.version_info[:2] != (3, 11):
        with pytest.raises(ArithmeticError, match="runtime/license changed"):
            check_runtime(ROOT)
        return
    actual = check_runtime(ROOT)
    assert actual["installed_reference"]["open_spiel"] == "2.0.2"
    assert actual["source_import"] == str(ROOT / "src/poker_ai/__init__.py")
    assert json.dumps(actual)


def test_child_watchdog_retains_timeout_and_terminates_fixture(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from medium_dcfr_new_cohort import native_run

    script = tmp_path / "sleeping.py"
    script.write_text("import time\ntime.sleep(2)\n")
    logs = tmp_path / "logs"
    logs.mkdir()
    monkeypatch.setattr(native_run, "CLI", script)
    monkeypatch.setattr(native_run, "clean_head", lambda _: "fixture-head")
    real_run = subprocess.run

    def sampled_ps(
        command: list[str], **kwargs: Any
    ) -> subprocess.CompletedProcess[str]:
        if command[0] == "ps":
            return subprocess.CompletedProcess(command, 0, stdout="")
        return cast(subprocess.CompletedProcess[str], real_run(command, **kwargs))

    monkeypatch.setattr(subprocess, "run", sampled_ps)
    with pytest.raises(TimeoutError, match="wall cap"):
        native_run.child(
            "profile-arm", 0, tmp_path / "unused", logs, timeout_seconds=0.05
        )
    finish = json.loads((logs / "profile-arm-00-finished.json").read_text())
    assert finish["status"] == "failed_retained"
    assert finish["returncode"] is not None
    assert (logs / "profile-arm-00-launch.json").is_file()
