"""Fictional process boundaries and prospective three-arm classification."""

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import known_turn_zero_mass_anchor.child as child  # noqa: E402
import known_turn_zero_mass_anchor.own as own  # noqa: E402
from known_turn_late_window.plan import GAMES  # noqa: E402
from known_turn_zero_mass_anchor.own import child_command  # noqa: E402
from known_turn_zero_mass_anchor.report import decision  # noqa: E402


def _cases(
    candidate: list[float], unanchored: list[float], whole: list[float]
) -> list[dict[str, Any]]:
    return [
        dict(
            game=game,
            candidate_fraction_initial_pot=candidate[index],
            unanchored_fraction_initial_pot=unanchored[index],
            whole_fraction_initial_pot=whole[index],
            candidate_coverage=dict(all=1.0, river=1.0),
            recall_violations=0,
        )
        for index, game in enumerate(GAMES)
    ]


def test_two_controls_absolute_and_regression_gates() -> None:
    good = _cases([0.005] * 4, [0.007] * 4, [0.008] * 4)
    assert decision(good)["classification"] == "positive"
    good[0]["whole_fraction_initial_pot"] = 0.003
    assert decision(good)["classification"] == "negative"
    good[0]["whole_fraction_initial_pot"] = 0.008
    good[0]["candidate_coverage"]["all"] = 0.949
    assert decision(good)["classification"] == "negative"
    tied = _cases([0.005] * 4, [0.005] * 4, [0.005] * 4)
    assert decision(tied)["classification"] == "inconclusive"


def test_strict_child_memory_and_registered_command(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    with pytest.raises(ValueError, match="unregistered"):
        child_command(tmp_path, 4, tmp_path / "path04")
    monkeypatch.setattr(child, "rss_bytes", lambda: 1_500_000_000)
    with pytest.raises(MemoryError, match="RSS cap"):
        child.check_memory()


@pytest.mark.parametrize("failure", [-1, 1])
def test_own_children_never_overlap_or_retry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, failure: int
) -> None:
    launched: list[int] = []
    active = [False]
    monkeypatch.setattr(
        own,
        "contract",
        lambda root: {
            "inputs": [{"game": game, "actual_work": 40_205_562} for game in GAMES]
        },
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
            self.pid = 20_000 + self.index
            self.code: int | None = None
            active[0] = True
            launched.append(self.index)

        def wait(self, timeout: float) -> int:
            assert active[0] and timeout > 0
            self.code = 1 if self.index == failure else 0
            if self.code == 0:
                self.output.mkdir()
                (self.output / "result.json").write_text(
                    json.dumps(
                        dict(
                            status="completed",
                            source_fingerprint="fictional-source",
                            index=self.index,
                            game=GAMES[self.index],
                            actual_work=40_205_562,
                            reference_calls=0,
                            no_new_training=True,
                            positive_rows_bitwise_unchanged=True,
                            zero_rows_bitwise_whole=True,
                            peak_rss_bytes=1000,
                        )
                    )
                )
            active[0] = False
            return self.code

        def poll(self) -> int | None:
            return self.code

    monkeypatch.setattr(subprocess, "Popen", FakeChild)
    if failure >= 0:
        with pytest.raises(RuntimeError, match="exited 1"):
            own.run(tmp_path, tmp_path / "raw")
        assert launched == [0, 1]
        assert (
            json.loads((tmp_path / "raw/failure.json").read_text())["completed_games"]
            == 1
        )
    else:
        own.run(tmp_path, tmp_path / "raw")
        assert launched == [0, 1, 2, 3]
        assert len(json.loads((tmp_path / "raw/result.json").read_text())["rows"]) == 4
