"""Real PR137 archive and fixed four-spot capability contracts."""

from __future__ import annotations

import dataclasses
import gzip
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType

import pytest
from numpy.random import default_rng

from poker_ai.engine import HoldemState

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

from saved_policy_capability.admit import forecast, verify_profile_raw  # noqa: E402
from saved_policy_capability.evaluate import (  # noqa: E402
    BLOCKS,
    EVALUATION_DEALS,
    STYLES,
    opponent_action,
    pair,
    play_to_terminal,
    root_return,
)
from saved_policy_capability.report import summarize  # noqa: E402
from saved_policy_capability.spot import (  # noqa: E402
    OWN_PATH,
    SPOTS,
    SavedSpotPolicy,
    UnsupportedSpotState,
    deal_supported_spot,
    load_pr137_pair,
    load_pr137_spot,
)

ROOT = Path(__file__).resolve().parents[1]


def load_play() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "multispot_terminal", SCRIPTS / "play_heads_up.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


PLAY = load_play()


@pytest.fixture(scope="module")
def policies() -> dict[str, tuple[SavedSpotPolicy, SavedSpotPolicy]]:
    return {name: load_pr137_pair(ROOT, name) for name in SPOTS}


def test_all_real_published_pairs_match_rows_and_receipts(
    policies: dict[str, tuple[SavedSpotPolicy, SavedSpotPolicy]],
) -> None:
    assert tuple(SPOTS) == ("dry-a", "wet-a", "dry-b", "wet-b")
    for name, (candidate, control) in policies.items():
        spec = SPOTS[name]
        assert candidate.spot == control.spot
        assert candidate.spot.name == spec.game
        assert candidate.spot.board == spec.board
        assert candidate.policy_sha256 == spec.candidate_sha256
        assert control.policy_sha256 == spec.control_sha256
        for policy, index, readout in (
            (candidate, spec.candidate_index, "average"),
            (control, spec.control_index, "linear_average"),
        ):
            path = (
                ROOT
                / OWN_PATH
                / "study"
                / f"path{index:02d}"
                / f"80000000-{readout}.json.gz"
            )
            saved = json.loads(gzip.decompress(path.read_bytes()))
            assert len(policy.rows) == len(saved["policy"]) == 8_340
            key = list(policy.rows)[1]
            actions, probabilities = policy.rows[key]
            assert list(actions) == saved["actions"][1]
            assert list(probabilities) == saved["policy"][1]


@pytest.mark.parametrize("name", tuple(SPOTS))
def test_each_spot_reaches_terminal_with_legal_observation_only_actions(
    name: str, policies: dict[str, tuple[SavedSpotPolicy, SavedSpotPolicy]]
) -> None:
    candidate, _ = policies[name]
    initial = deal_supported_spot(candidate.spot, default_rng(19))
    terminal, actions = play_to_terminal(
        initial, candidate, "passive", default_rng(7), default_rng(11)
    )
    assert terminal.terminal and terminal.dealer is not None
    assert actions
    assert len(terminal.dealer.board) == 5
    assert sum(terminal.dealer.stacks) == 400
    assert root_return(terminal) == terminal.dealer.net_payoffs[1]


def test_opponents_request_only_their_own_observation(
    policies: dict[str, tuple[SavedSpotPolicy, SavedSpotPolicy]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    candidate, _ = policies["wet-a"]
    state = deal_supported_spot(candidate.spot, default_rng(7))
    assert state.dealer is not None and state.actor == 0
    original = HoldemState.observe
    seats: list[int] = []

    def observed(self: HoldemState, seat: int) -> object:
        seats.append(seat)
        return original(self, seat)

    monkeypatch.setattr(HoldemState, "observe", observed)
    for style in STYLES:
        assert opponent_action(state, style, default_rng(2)) in state.actions
    assert len(seats) >= len(STYLES)
    assert set(seats) == {0}


def test_pair_repeats_one_chance_world_and_chip_accounting(
    policies: dict[str, tuple[SavedSpotPolicy, SavedSpotPolicy]],
) -> None:
    candidate, control = policies["dry-b"]
    first = pair("dry-b", "uniform", 123, 2, candidate, control)
    assert first == pair("dry-b", "uniform", 123, 2, candidate, control)
    assert (
        first["difference_chips"] == first["candidate_chips"] - first["control_chips"]
    )
    assert len(first["future"]) == 1


def test_cli_routes_one_requested_spot_and_keeps_baseline_separate(
    policies: dict[str, tuple[SavedSpotPolicy, SavedSpotPolicy]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import saved_policy_capability.spot as spot_module

    selected: list[str] = []

    def selected_load(root: Path, name: str) -> SavedSpotPolicy:
        assert root == ROOT
        selected.append(name)
        return policies[name][0]

    monkeypatch.setattr(spot_module, "load_pr137_spot", selected_load)
    messages: list[str] = []
    PLAY.run_saved_spot(
        spot_name="wet-b", seed=4, read=lambda _: "quit", write=messages.append
    )
    assert selected == ["wet-b"]
    assert any("known wet-b" in line for line in messages)
    assert any("Bot cards: [hidden]" in line for line in messages)
    assert not any("HAND RESULT" in line for line in messages)
    with pytest.raises(SystemExit) as baseline_spot:
        PLAY.main(["--spot", "dry-a"])
    assert baseline_spot.value.code == 2


@pytest.mark.parametrize(
    ("choice", "name"),
    (("1", "dry-a"), ("2", "wet-a"), ("3", "dry-b"), ("4", "wet-b")),
)
def test_entry_menu_loads_only_chosen_real_policy_to_action_prompt(
    choice: str, name: str
) -> None:
    answers = iter((choice, "quit"))
    output: list[str] = []
    PLAY.run_entry_menu(read=lambda _: next(answers), write=output.append)
    assert any(f"Loading {name} saved policy" in line for line in output)
    assert any(f"known {name}" in line for line in output)
    assert any("Supported actions:" in line for line in output)
    assert any("Bot cards: [hidden]" in line for line in output)
    assert not any("HAND RESULT" in line for line in output)


def test_unsupported_spot_and_changed_board_fail_closed(
    policies: dict[str, tuple[SavedSpotPolicy, SavedSpotPolicy]],
) -> None:
    with pytest.raises(UnsupportedSpotState, match="unsupported saved spot"):
        load_pr137_spot(ROOT, "not-a-published-game")
    candidate, _ = policies["dry-a"]
    bad = dataclasses.replace(
        candidate.spot, board=tuple(reversed(candidate.spot.board))
    )
    with pytest.raises(UnsupportedSpotState, match="four published"):
        deal_supported_spot(bad, default_rng(1))


def test_tampered_nondefault_snapshot_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    target = ROOT / OWN_PATH / "study/path07/80000000-average.json.gz"
    original = Path.read_bytes

    def changed(path: Path) -> bytes:
        data = original(path)
        return data + b"changed" if path == target else data

    monkeypatch.setattr(Path, "read_bytes", changed)
    with pytest.raises(ArithmeticError, match="archive member changed"):
        load_pr137_spot(ROOT, "wet-b")


def synthetic_grid(difference: int) -> list[dict[str, object]]:
    return [
        {
            "spot": name,
            "style": style,
            "block_seed": seed,
            "deal_index": deal,
            "candidate_chips": difference,
            "control_chips": 0,
            "difference_chips": difference,
            "candidate_actions": [1],
            "control_actions": [1],
        }
        for name in SPOTS
        for style in STYLES
        for seed in BLOCKS
        for deal in range(EVALUATION_DEALS)
    ]


def test_fixed_grid_and_classification_reject_missing_or_duplicate() -> None:
    positive = summarize(synthetic_grid(1))
    assert positive["pairs"] == 6_144
    assert len(positive["cells"]) == 12
    assert positive["classification"] == "positive_conditional"
    assert positive["aggregate_equal_weight_mean_pots"] == pytest.approx(1 / 36)
    negative = summarize(synthetic_grid(-1))
    assert negative["classification"] == "negative_aggregate"
    incomplete = synthetic_grid(0)[:-1]
    with pytest.raises(ArithmeticError, match="incomplete"):
        summarize(incomplete)
    repeated = synthetic_grid(0)
    repeated[-1] = repeated[0]
    with pytest.raises(ArithmeticError, match="duplicate"):
        summarize(repeated)


def test_forecast_admits_only_complete_profile_with_same_source() -> None:
    profile = {
        "stage": "profile",
        "status": "complete",
        "pairs": 192,
        "metadata": {"source_sha256": "source"},
        "peak_rss_bytes": 400_000_000,
        "whole_seconds": 50.0,
        "load_seconds": 40.0,
        "hand_seconds": 2.0,
    }
    assert forecast(profile, "source") == 328
    with pytest.raises(ArithmeticError, match="source/resource"):
        forecast(profile, "wrong")
    profile["hand_seconds"] = 11.0
    with pytest.raises(ArithmeticError, match="forecast rejected"):
        forecast(profile, "source")
    profile["hand_seconds"] = float("nan")
    with pytest.raises(ArithmeticError, match="finite and nonnegative"):
        forecast(profile, "source")


def test_score_blind_profile_rejects_nonempty_or_altered_raw() -> None:
    profile = {"raw_sha256": hashlib.sha256(b"").hexdigest()}
    verify_profile_raw(profile, b"")
    with pytest.raises(ArithmeticError, match="score-blind"):
        verify_profile_raw(profile, b"outcome")
    with pytest.raises(ArithmeticError, match="score-blind"):
        verify_profile_raw({"raw_sha256": "altered"}, b"")
