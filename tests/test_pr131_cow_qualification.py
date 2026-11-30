"""Focused operator checks; these do not run the historical optional suite."""

import os
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import pr131_cow_qualification as operator  # noqa: E402


def test_rebind_changes_only_copied_paths(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "repo"
    work = tmp_path / "isolated"
    original = root / "original-env"
    copied = work / "env"
    original_python = root.parent / "python/cpython-3.12.15-macos-aarch64-none"
    for directory in (
        original / "bin",
        copied / "bin",
        copied / "lib/python3.12/site-packages",
        root / "src",
    ):
        directory.mkdir(parents=True)
    wrapper = f"#!{original / 'bin/python'}\n"
    (original / "bin/pytest").write_text(wrapper)
    (copied / "bin/pytest").write_text(wrapper)
    (copied / "bin/python").symlink_to(original_python / "bin/python3.12")
    editable = copied / "lib/python3.12/site-packages/_editable_impl_poker_ai.pth"
    editable.write_text(str(root / "src") + "\n")
    (copied / "pyvenv.cfg").write_text(f"home = {original_python / 'bin'}\n")
    monkeypatch.setattr(operator, "ROOT", root)
    monkeypatch.setattr(operator, "WORK", work)

    changes = operator.rebind(original, copied, work / "checkout")

    assert len(changes) == 4
    assert (copied / "bin/python").readlink() == work / "python/bin/python3.12"
    assert str(copied) in (copied / "bin/pytest").read_text()
    assert editable.read_text() == str(work / "checkout/src") + "\n"
    assert str(work / "python") in (copied / "pyvenv.cfg").read_text()
    assert (original / "bin/pytest").read_text() == wrapper


def test_owned_process_is_stopped_at_deadline(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(operator, "OUT", tmp_path)
    with pytest.raises(TimeoutError):
        operator.run_logged(
            "deadline",
            [sys.executable, "-c", "import time; time.sleep(30)"],
            tmp_path,
            time.monotonic() + 0.5,
        )
    pid = __import__("json").loads((tmp_path / "deadline-pid.json").read_text())["pid"]
    with pytest.raises(ProcessLookupError):
        os.kill(pid, 0)


def test_partial_setup_is_not_restarted(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    work = tmp_path / "previous-attempt"
    work.mkdir()
    monkeypatch.setattr(operator, "WORK", work)
    with pytest.raises(RuntimeError, match="one-time setup already exists"):
        operator.setup("unused-head")
