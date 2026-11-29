"""A failed new child remains retained without a retry."""

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from known_turn_zero_row_reach_recovery import process  # noqa: E402
from known_turn_zero_row_reach_recovery.gate import GAMES  # noqa: E402


def test_first_failed_child_is_retained_without_retry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    launched: list[list[str]] = []

    class FailedChild:
        pid = 43210

        def __init__(self, command: list[str], **kwargs: Any) -> None:
            launched.append(command)

        def wait(self, timeout: float | None = None) -> int:
            return 7

    monkeypatch.setattr(process, "clean_head", lambda root: "fictional-head")
    monkeypatch.setattr(process, "source_fingerprint", lambda root: "fictional-source")
    monkeypatch.setattr(process, "require_admission", lambda root, source: None)
    monkeypatch.setattr(subprocess, "Popen", FailedChild)
    output = tmp_path / "one-run"
    with pytest.raises(ArithmeticError, match="no retry"):
        process.run(tmp_path, output)
    failure = json.loads((output / "failure.json").read_text())
    assert failure == {
        "index": 0,
        "game": GAMES[0],
        "status": "child_failed",
        "child_pid": 43210,
        "exit_code": 7,
        "complete_children": 0,
    }
    assert len(launched) == 1
    assert launched[0][1] == "scripts/study_known_turn_zero_row_reach_recovery.py"
    assert not (output / "path01-started.json").exists()
