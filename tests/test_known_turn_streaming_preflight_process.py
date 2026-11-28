"""Fictional serial children, zero mass and strict resource decisions."""

import json
import subprocess
from pathlib import Path
from typing import Any

import pytest
from known_turn_late_window.plan import GAMES
from known_turn_streaming_preflight import child, own
from known_turn_streaming_preflight.own import child_command
from known_turn_streaming_preflight.proof import fictional_proof
from known_turn_streaming_preflight.report import decision


def _rows(peak: int) -> list[dict[str, Any]]:
    return [
        dict(
            index=index,
            status="completed_unscored",
            candidate_score_calls=0,
            comparison_reference_calls=0,
            recall_violations=0,
            peak_rss_bytes=peak,
        )
        for index in range(4)
    ]


def test_fictional_four_children_and_receipt() -> None:
    record = fictional_proof()
    assert record["status"] == "proof_passed"
    assert record["real_mass_opened"] is False
    assert record["real_policy_scored"] is False
    assert record["zero_mass_uniform_fallback"] is True
    assert [row["index"] for row in record["toy_children"]] == [0, 1, 2, 3]


def test_strict_resource_and_no_score_boundary() -> None:
    rows = _rows(1_499_999_999)
    assert decision(rows, 899.999) == "resource_pass_only"
    assert decision(rows, 900) == "inconclusive_resource"
    rows[0]["peak_rss_bytes"] = 1_500_000_000
    assert decision(rows, 100) == "inconclusive_resource"
    rows[0]["peak_rss_bytes"] = 100
    rows[0]["candidate_score_calls"] = 1
    assert decision(rows, 100) == "inconclusive_resource"


def test_child_identity_and_memory_are_strict(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    with pytest.raises(ValueError, match="unregistered"):
        child_command(tmp_path, 4, tmp_path / "path04")
    monkeypatch.setattr(child, "rss_bytes", lambda: 1_500_000_000)
    with pytest.raises(MemoryError, match="RSS cap"):
        child.check_memory()


@pytest.mark.parametrize("fail_at", [-1, 1])
def test_parent_never_overlaps_or_retries_children(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fail_at: int
) -> None:
    started: list[int] = []
    active = [False]
    monkeypatch.setattr(
        own, "contract", lambda root: {"inputs": [{"game": game} for game in GAMES]}
    )
    monkeypatch.setattr(own, "clean_head", lambda root: "fictional-head")
    monkeypatch.setattr(own, "source_fingerprint", lambda root: "fictional-source")
    monkeypatch.setattr(own, "require_admission", lambda root, fingerprint: None)

    class FakeChild:
        def __init__(
            self,
            command: list[str],
            cwd: Path,
            stdout: Any,
            stderr: Any,
            start_new_session: bool,
        ) -> None:
            assert not active[0]
            assert cwd == tmp_path and start_new_session
            self.index = int(command[4])
            self.output = Path(command[-1])
            self.pid = 10_000 + self.index
            self.code: int | None = None
            active[0] = True
            started.append(self.index)

        def wait(self, timeout: float) -> int:
            assert active[0] and timeout > 0
            self.code = 1 if self.index == fail_at else 0
            if self.code == 0:
                self.output.mkdir()
                (self.output / "result.json").write_text(
                    json.dumps(
                        dict(
                            status="completed_unscored",
                            source_fingerprint="fictional-source",
                            index=self.index,
                            game=GAMES[self.index],
                            candidate_score_calls=0,
                            comparison_reference_calls=0,
                            recall_violations=0,
                            peak_rss_bytes=1000,
                        )
                    )
                )
            active[0] = False
            return self.code

        def poll(self) -> int | None:
            return self.code

    monkeypatch.setattr(subprocess, "Popen", FakeChild)
    if fail_at >= 0:
        with pytest.raises(RuntimeError, match="exited 1"):
            own.run(tmp_path, tmp_path / "raw")
        assert started == [0, 1]
        assert (
            json.loads((tmp_path / "raw/failure.json").read_text())["completed_games"]
            == 1
        )
    else:
        own.run(tmp_path, tmp_path / "raw")
        assert started == [0, 1, 2, 3]
        result = json.loads((tmp_path / "raw/result.json").read_text())
        assert result["status"] == "completed_unscored" and len(result["rows"]) == 4
