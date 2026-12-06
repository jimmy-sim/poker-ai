"""Fictional math and guard tests for process-isolated saved-policy audit."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from medium_audit_memory.gate import contract, digest  # noqa: E402
from medium_audit_memory.ledger import forward_return  # noqa: E402
from medium_audit_memory.math import forecast, reconcile  # noqa: E402


def settings() -> dict[str, Any]:
    return dict(
        games=["dry", "wet"],
        arms=["S", "D"],
        opponents=["passive", "pressure", "uniform"],
        native_case_count=4,
        prior_48_case_native_seconds=383.04340299998876,
        forward_root_count=12,
        forward_allowance_each_seconds=10,
        conservative_multiplier=2,
        forecast_fixed_reserve_seconds=120,
        audit_whole_cap_seconds=900,
        rss_cap_bytes_strict=1_500_000_000,
        absolute_error_tolerance_chips_strict=1e-9,
    )


def complete_rows() -> list[dict[str, Any]]:
    return [
        dict(
            game=game,
            arm=arm,
            scalar_error_chips=0.0,
            peak_rss_bytes=100_000_000,
            returns=[
                dict(opponent=style, error_chips=0.0)
                for style in settings()["opponents"]
            ],
        )
        for game in settings()["games"]
        for arm in settings()["arms"]
    ]


def test_forecast_is_strict_and_uses_slowest_cold_child() -> None:
    assert forecast([1, 2, 3, 4], settings())["load_bound_seconds"] == 16
    assert forecast([1, 2, 3, 4], settings())["status"] == "admitted"
    assert forecast([100] * 4, settings())["status"] == "rejected"
    with pytest.raises(ArithmeticError):
        forecast([1, 2], settings())
    with pytest.raises(ArithmeticError):
        forecast([1, 2, float("nan"), 4], settings())


def test_reconciliation_rejects_missing_reordered_or_bad_cells() -> None:
    rows = complete_rows()
    assert reconcile(rows, settings())["return_count"] == 12
    with pytest.raises(ArithmeticError, match="cases"):
        reconcile(rows[:-1], settings())
    rows = complete_rows()
    rows[0]["returns"].reverse()
    with pytest.raises(ArithmeticError, match="opponents"):
        reconcile(rows, settings())
    rows = complete_rows()
    rows[2]["scalar_error_chips"] = 1e-9
    with pytest.raises(ArithmeticError, match="mismatch"):
        reconcile(rows, settings())
    rows = complete_rows()
    rows[3]["peak_rss_bytes"] = 1_500_000_000
    with pytest.raises(ArithmeticError, match="RSS"):
        reconcile(rows, settings())


def test_forward_ledger_matches_independent_backward_value() -> None:
    from poker_ai.postflop.game import load_spot
    from poker_ai.postflop.tree import SpotTree

    tree = SpotTree.build(load_spot(ROOT / "configs/learning-spots/dev_low_oop.json"))
    policy = tree.uniform()
    observed, mass = forward_return(tree, policy)
    assert mass == pytest.approx(1.0, abs=1e-12)
    assert observed == pytest.approx(-tree.values(policy)[0], abs=1e-9)
    bad = ((2.0,) * len(policy[0]), *policy[1:])
    with pytest.raises(ValueError):
        forward_return(tree, bad)


def test_analytic_weighted_chance_payoff_and_zero_sum() -> None:
    # Two fictional terminal worlds: 3/4 of +4 chips and 1/4 of -2.
    class ToyTree:
        states = [
            SimpleNamespace(terminal=False, chance=True),
            SimpleNamespace(
                terminal=True,
                payoff=-4.0,
                dealer=SimpleNamespace(net_payoffs=(-4.0, 4.0)),
            ),
            SimpleNamespace(
                terminal=True,
                payoff=2.0,
                dealer=SimpleNamespace(net_payoffs=(2.0, -2.0)),
            ),
        ]
        children = [(1, 2), (), ()]
        chance_probabilities = [(0.75, 0.25), (), ()]
        information = [0, 0, 0]

        @staticmethod
        def validate_policy(_policy: Any) -> None:
            return None

    from typing import cast

    from poker_ai.postflop.tree import SpotTree

    toy = cast(SpotTree, cast(object, ToyTree()))
    observed, mass = forward_return(toy, ())
    assert observed == pytest.approx(2.5)
    assert mass == pytest.approx(1.0)
    ToyTree.states[1].dealer.net_payoffs = (-4.0, 3.0)
    with pytest.raises(ArithmeticError, match="zero-sum"):
        forward_return(toy, ())


def test_input_byte_guard_rejects_missing_link_and_altered_data(tmp_path: Path) -> None:
    item = tmp_path / "data.json"
    item.write_text(json.dumps({"a": 1}))
    before = digest(item)
    item.write_text(json.dumps({"a": 2}))
    assert digest(item) != before
    item.unlink()
    with pytest.raises(ArithmeticError, match="missing"):
        digest(item)
    item.symlink_to(tmp_path / "other.json")
    with pytest.raises(ArithmeticError, match="linked"):
        digest(item)


def test_published_contract_verifies_real_protocol_without_policy_load() -> None:
    data = contract(ROOT)
    assert data["schema"] == "medium-audit-memory-v1"
    assert data["reference"]["use"] == "comparison_only"


def test_unqualified_source_stops_before_saved_policy_load(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from medium_audit_memory.child import one_case

    def forbidden(*_args: Any, **_kwargs: Any) -> None:
        raise AssertionError("saved policy must not load before source receipt")

    def forbidden_receipt(*_args: Any, **_kwargs: Any) -> None:
        raise FileNotFoundError("simulated missing exact-source receipt")

    monkeypatch.setattr("medium_audit_memory.child.context", forbidden)
    monkeypatch.setattr("medium_audit_memory.child.require_stage", forbidden_receipt)
    with pytest.raises(FileNotFoundError):
        one_case(ROOT, 0, 0, score_blind=True)


@pytest.mark.parametrize("failure", ["crash", "timeout"])
def test_child_failure_is_retained_without_next_case(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, failure: str
) -> None:
    from medium_audit_memory import process

    setup = settings() | {"score_blind_profile_cap_seconds": 2}
    monkeypatch.setattr(process, "contract", lambda _root: setup)
    monkeypatch.setattr(process, "clean_head", lambda _root: "a" * 40)
    monkeypatch.setattr(process, "source_fingerprint", lambda _root: "b" * 64)
    monkeypatch.setattr(process, "require_stage", lambda *_args: None)
    monkeypatch.setattr(process, "parent_peak_rss", lambda: 1)
    monkeypatch.setattr(process, "live_rss", lambda _pid: 1)
    monkeypatch.setattr("medium_audit_memory.process.time.sleep", lambda _seconds: None)

    class FakeChild:
        pid = 12345
        returncode: int | None = None
        terminated = False

        def __init__(self, *_args: Any, **_kwargs: Any) -> None:
            from medium_audit_memory.child import append_event

            case = Path(_args[0][5])
            append_event(case.with_suffix(".events.jsonl"), dict(stage="loaded"))

        def poll(self) -> int | None:
            if failure == "crash":
                self.returncode = 7
            return self.returncode

        def terminate(self) -> None:
            self.terminated = True

        def wait(self, timeout: int) -> int:
            assert timeout == 10
            self.returncode = -15
            return self.returncode

    monkeypatch.setattr("medium_audit_memory.process.subprocess.Popen", FakeChild)
    if failure == "timeout":
        clock = iter([0.0, 0.1, 0.2, 2.1, 2.2])
        monkeypatch.setattr(
            "medium_audit_memory.process.time.perf_counter", lambda: next(clock)
        )
    output = tmp_path / "profile"
    with pytest.raises((RuntimeError, TimeoutError)):
        process.run_children(ROOT, output, score_blind=True)
    retained = json.loads((output / "failure.json").read_bytes())
    assert retained["status"] == "failed_retained"
    assert retained["active"]["pid"] == 12345
    assert (output / "case00-started.json").is_file()
    assert json.loads((output / "case00.events.jsonl").read_text()) == {
        "stage": "loaded"
    }
    assert not (output / "case01-started.json").exists()


def test_unresponsive_owned_child_is_killed_and_reaped() -> None:
    from subprocess import TimeoutExpired

    from medium_audit_memory.process import stop_owned_child

    class HungChild:
        terminated = False
        killed = False
        waits = 0

        def poll(self) -> None:
            return None

        def terminate(self) -> None:
            self.terminated = True

        def kill(self) -> None:
            self.killed = True

        def wait(self, timeout: int) -> int:
            assert timeout == 10
            self.waits += 1
            if self.waits == 1:
                raise TimeoutExpired("fictional", 10)
            return -9

    from subprocess import Popen
    from typing import cast

    fake = HungChild()
    stop_owned_child(cast(Popen[bytes], cast(object, fake)))
    assert fake.terminated and fake.killed and fake.waits == 2
