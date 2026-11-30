"""Focused guards for the one-time historical test-child observer."""

import subprocess
import sys
from pathlib import Path

import pytest

from scripts import pr131_direct_child_observation as observer


def test_environment_routes_caches_and_exact_source(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(observer, "OUT", tmp_path)
    monkeypatch.setattr(observer, "CHECKOUT", tmp_path / "checkout")
    env = observer.environment()
    assert env["PYTHONPATH"] == f"{tmp_path}/checkout/src:{tmp_path}/checkout/scripts"
    assert env["PYTHONDONTWRITEBYTECODE"] == "1"
    assert env["XDG_CACHE_HOME"] == str(tmp_path / "xdg-cache")
    assert env["MPLCONFIGDIR"] == str(tmp_path / "matplotlib-cache")
    assert env["NUMBA_CACHE_DIR"] == str(tmp_path / "numba-cache")


def test_child_rows_targets_only_the_two_historical_scripts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fake_run(
        command: list[str], **_kwargs: object
    ) -> subprocess.CompletedProcess[str]:
        if command[:2] == ["pgrep", "-P"]:
            return subprocess.CompletedProcess(command, 0, "101\n102\n103\n", "")
        pid = command[2]
        script = {
            "101": "python -c 'import earlier_source_profile_support as reader'",
            "102": "python -c 'import inspect_archive_reader as reader'",
            "103": "python -c 'print(1)'",
        }[pid]
        return subprocess.CompletedProcess(command, 0, script, "")

    monkeypatch.setattr(subprocess, "run", fake_run)
    assert observer.child_rows(99) == [
        (101, "earlier_source_profile_support as reader"),
        (102, "inspect_archive_reader as reader"),
    ]


def test_setup_refuses_existing_attempt(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(observer, "OUT", tmp_path)
    with pytest.raises(RuntimeError, match="one-time setup already exists"):
        observer.setup("any-head")


def test_terminate_group_stops_owned_process() -> None:
    process = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(30)"],
        start_new_session=True,
    )
    try:
        observer.terminate_group(process)
        assert process.poll() is not None
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()
