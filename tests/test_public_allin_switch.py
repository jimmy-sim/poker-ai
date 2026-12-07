"""Analytic observation-only switch and published-archive structural guards."""

import json
import subprocess
import sys
import time
from pathlib import Path
from textwrap import dedent
from types import SimpleNamespace
from typing import Any, cast

import pytest

from poker_ai.engine import Action, ActionKind, Observation
from poker_ai.postflop.game import Spot
from poker_ai.postflop.tree import SpotTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from public_allin_switch import evaluate as scoring  # noqa: E402
from public_allin_switch import policy as switch  # noqa: E402
from public_allin_switch import run as runner  # noqa: E402


class _Dealer:
    def __init__(self, actor: int, opponent_allin: bool) -> None:
        self.actor = actor
        self.opponent_allin = opponent_allin

    def observe(self, seat: int) -> Observation:
        assert seat == self.actor  # No hidden opposing seat observation is queried.
        stacks = (0, 10) if self.opponent_allin and seat == 1 else (10, 10)
        call = 10 if self.opponent_allin else 0
        return cast(
            Observation,
            SimpleNamespace(
                actor=seat,
                seat=seat,
                stacks=stacks,
                hole_cards=(0, 1) if seat == 0 else (2, 3),
                board=(4, 5, 6, 7),
                legal_actions=SimpleNamespace(
                    call_amount=call,
                    can_fold=call > 0,
                    can_check=call == 0,
                ),
            ),
        )


def _state(actor: int, *, allin: bool = False, payoff: int | None = None) -> Any:
    return SimpleNamespace(
        actor=actor,
        chance=False,
        terminal=payoff is not None,
        dealer=_Dealer(actor, allin),
        payoff=payoff or 0,
    )


def _toy() -> SpotTree:
    return SpotTree(
        spot=cast(
            Spot, SimpleNamespace(rules=SimpleNamespace(action_abstraction=None))
        ),
        states=(
            _state(0),
            _state(1),
            _state(1, allin=True),
            _state(1, payoff=0),
            _state(1, payoff=-10),
            _state(1, payoff=0),
            _state(1, payoff=-20),
        ),
        children=((1, 2), (3, 4), (5, 6), (), (), (), ()),
        information=(0, 1, 2, -1, -1, -1, -1),
        representatives=(0, 1, 2),
        keys=("opponent", "ordinary", "allin"),
        owners=(0, 1, 1),
        menus=((0, 1), (0, 1), (0, 1)),
        chance_probabilities=((), (), (), (), (), (), ()),
        payoffs=(0, 0, 0, 0, -10, 0, -20),
    )


def _menu(observation: Observation, _: Any) -> tuple[tuple[int, Action], ...]:
    legal = observation.legal_actions
    assert legal is not None
    if legal.call_amount:
        return ((0, Action(ActionKind.FOLD)), (1, Action(ActionKind.CALL)))
    return ((0, Action(ActionKind.CHECK)), (1, Action(ActionKind.RAISE_TO, 10)))


def test_analytic_hard_row_switch_and_identical_policy(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(switch, "observation_actions", _menu)
    tree = _toy()
    d = {key: ((0, 1), (0.25, 0.75)) for key in tree.keys}
    s = {key: ((0, 1), (0.75, 0.25)) for key in tree.keys}
    policy, mask = switch.hybrid_policy(tree, d, s)
    assert mask == (False, False, True)
    assert policy == ((0.25, 0.75), (0.25, 0.75), (0.75, 0.25))
    # By hand: 1/4*(3/4*10) + 3/4*(1/4*20) = 5.625 seat-1 chips.
    assert -tree.values(policy)[0] == 5.625
    same, _ = switch.hybrid_policy(tree, d, d)
    assert same == tuple(row[1] for row in d.values())


def test_analytic_uniform_opponent_and_switched_reach(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(switch, "observation_actions", _menu)
    monkeypatch.setattr(scoring, "observation_actions", _menu)
    tree = _toy()
    d = {key: ((0, 1), (0.25, 0.75)) for key in tree.keys}
    s = {key: ((0, 1), (0.75, 0.25)) for key in tree.keys}
    hybrid, selected = switch.hybrid_policy(tree, d, s)
    uniform = scoring.fixed_opponent_policy(tree, hybrid, "uniform")
    # Uniform root sends half the weighted deals down each branch. The only
    # switched information row is reached on the second branch with mass 1/2.
    value, switched = scoring.exact_return_and_switch_reach(tree, uniform, selected)
    assert value == 0.5 * (0.75 * 10) + 0.5 * (0.25 * 20)
    assert switched == 0.5
    with pytest.raises(ArithmeticError, match="length"):
        scoring.exact_return_and_switch_reach(tree, uniform, ())
    with pytest.raises(ValueError, match="style"):
        scoring.fixed_opponent_policy(tree, hybrid, cast(Any, "unknown"))


def test_corrupt_rows_or_observation_fail(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(switch, "observation_actions", _menu)
    tree = _toy()
    d = {key: ((0, 1), (0.5, 0.5)) for key in tree.keys}
    with pytest.raises(ArithmeticError, match="missing"):
        switch.hybrid_policy(tree, {"ordinary": d["ordinary"]}, d)
    bad_menu = {**d, "allin": ((1, 0), (0.5, 0.5))}
    with pytest.raises(ArithmeticError, match="order"):
        switch.hybrid_policy(tree, d, bad_menu)
    bad_mass = {**d, "allin": ((0, 1), (0.6, 0.6))}
    with pytest.raises(ArithmeticError, match="normalize"):
        switch.hybrid_policy(tree, d, bad_mass)
    observed = _Dealer(1, True).observe(1)
    monkeypatch.setattr(
        switch, "observation_actions", lambda *_: ((9, Action(ActionKind.FOLD)),)
    )
    with pytest.raises(ArithmeticError, match="menu"):
        switch.allin_switch(observed, (0, 1), cast(Any, None))


def test_real_dry_b_archive_structural_selection_without_score() -> None:
    """No real-policy expected value or exploitability is calculated here."""
    from saved_policy_capability.spot import (
        ARM,
        CONTROL_ARM,
        _authenticated_tree,
        _read_policy,
    )

    spec, matrix = _authenticated_tree(ROOT, "dry-b")
    candidate = _read_policy(
        ROOT, matrix, spec, spec.candidate_index, ARM, "average", spec.candidate_sha256
    )
    signed = _read_policy(
        ROOT,
        matrix,
        spec,
        spec.control_index,
        CONTROL_ARM,
        "linear_average",
        spec.control_sha256,
    )
    hybrid, selected = switch.hybrid_policy(matrix.source, candidate.rows, signed.rows)
    scoring.checked_game(matrix.source)
    assert len(hybrid) == len(matrix.source.keys) == 8340
    assert any(selected)
    assert all(
        hybrid[i] == (signed.rows if choose else candidate.rows)[key][1]
        for i, (key, choose) in enumerate(
            zip(matrix.source.keys, selected, strict=True)
        )
    )


def test_own_launcher_accepts_existing_log_directory(
    tmp_path: Path,
) -> None:
    """Exercise the real launcher guard in a fresh process with an existing log."""
    output = tmp_path / "own"
    output.mkdir()
    (output / "job.txt").write_text("recorded before launch\n")
    admission = tmp_path / "admission.json"
    admission.write_text("{}\n")
    child_code = dedent(
        """\
        import json
        import sys
        from pathlib import Path

        sys.path.insert(0, str(Path.cwd() / "scripts"))
        from public_allin_switch import run as runner

        calls = []
        runner.own = lambda _root, source, target, _started: calls.append(
            (str(source), str(target))
        )
        sys.argv = ["run", "own", "--input", sys.argv[1], "--output", sys.argv[2]]
        runner.main()
        print(json.dumps({
            "calls": calls,
            "peak_rss_bytes": runner.peak_rss(),
            "rss_cap_bytes": runner.RSS_CAP,
        }))
        """
    )
    completed = subprocess.run(
        [sys.executable, "-c", child_code, str(admission), str(output)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert completed.returncode == 0, completed.stderr
    result = json.loads(completed.stdout)
    assert result["calls"] == [[str(admission), str(output)]]
    assert result["rss_cap_bytes"] == 1_500_000_000
    assert 0 < result["peak_rss_bytes"] < result["rss_cap_bytes"]
    assert (output / "job.txt").read_text() == "recorded before launch\n"
    assert sorted(path.name for path in output.iterdir()) == ["job.txt"]
    assert admission.read_text() == "{}\n"


def test_own_launcher_rejects_frozen_peak_cap(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An observed peak at the original threshold still stops the launcher."""
    assert runner.RSS_CAP == 1_500_000_000
    monkeypatch.setattr(runner, "peak_rss", lambda: runner.RSS_CAP)
    with pytest.raises(MemoryError, match="frozen peak RSS cap reached"):
        runner.guard(time.monotonic(), runner.OWN_CAP)
