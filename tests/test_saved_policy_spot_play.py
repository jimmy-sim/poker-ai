"""Real PR137 archive loading and restricted Terminal play boundaries."""

import dataclasses
import gzip
import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType

import pytest
from numpy.random import default_rng

from poker_ai.engine import Observation

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

from saved_policy_capability.spot import (  # noqa: E402
    OWN_PATH,
    POLICY_SHA256,
    SavedSpotPolicy,
    UnsupportedSpotState,
    deal_supported_spot,
    load_pr137_dry_a,
    observation_actions,
)


def load_play() -> ModuleType:
    path = SCRIPTS / "play_heads_up.py"
    spec = importlib.util.spec_from_file_location("saved_spot_terminal", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


PLAY = load_play()
ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def policy() -> SavedSpotPolicy:
    return load_pr137_dry_a(ROOT)


def test_actual_published_average_and_action_order(policy: SavedSpotPolicy) -> None:
    path = ROOT / OWN_PATH / "study/path02/80000000-average.json.gz"
    saved = json.loads(gzip.decompress(path.read_bytes()))
    assert policy.policy_sha256 == POLICY_SHA256
    assert len(policy.rows) == len(saved["policy"]) == 8_340
    assert saved["metadata"]["readout"] == "average"
    assert saved["metadata"]["work_label"] == 80_000_000
    key = list(policy.rows)[1]
    actions, probabilities = policy.rows[key]
    assert list(actions) == saved["actions"][1] == [1, 2, 3]
    assert list(probabilities) == saved["policy"][1]
    assert probabilities == pytest.approx(
        (0.47718465709397345, 0.522801307549251, 1.4035356775515053e-05)
    )


def test_deal_and_bot_action_are_reproducible_and_observation_only(
    policy: SavedSpotPolicy,
) -> None:
    first = deal_supported_spot(policy.spot, default_rng(7))
    second = deal_supported_spot(policy.spot, default_rng(7))
    assert first == second
    assert first.dealer is not None
    assert first.dealer.board == policy.spot.board
    turn = first.child(1)  # Human checks; bot now acts from its own observation.
    assert turn.dealer is not None and turn.actor == 1
    observation = turn.dealer.observe(1)
    assert type(observation) is Observation
    assert observation.hole_cards == turn.dealer.hole_cards[1]
    assert observation.hole_cards != turn.dealer.hole_cards[0]
    action = policy.action(observation, default_rng(19))
    assert action == policy.action(observation, default_rng(19))
    assert action in observation_actions(
        observation, policy.spot.rules.action_abstraction
    )
    assert action[0] in turn.actions


def test_unsupported_observation_and_human_size_fail_closed(
    policy: SavedSpotPolicy,
) -> None:
    state = deal_supported_spot(policy.spot, default_rng(7)).child(1)
    assert state.dealer is not None
    observation = state.dealer.observe(1)
    with pytest.raises(UnsupportedSpotState, match="turn and river"):
        policy.action(dataclasses.replace(observation, board=()), default_rng(1))
    with pytest.raises(UnsupportedSpotState, match="outside the saved spot"):
        policy.action(
            dataclasses.replace(observation, board=tuple(reversed(observation.board))),
            default_rng(1),
        )
    human = deal_supported_spot(policy.spot, default_rng(7))
    assert human.dealer is not None
    parsed = PLAY.parse_action("raise 40", human.dealer.legal_actions)
    allowed = observation_actions(
        human.dealer.observe(0), policy.spot.rules.action_abstraction
    )
    assert parsed not in (action for _, action in allowed)


def test_complete_hand_retries_hides_bot_and_conserves_chips(
    policy: SavedSpotPolicy,
) -> None:
    initial = deal_supported_spot(policy.spot, default_rng(7))
    assert initial.dealer is not None
    bot_cards = PLAY.cards(initial.dealer.hole_cards[1])
    messages: list[str] = []
    bad_once = True

    def read(_: str) -> str:
        nonlocal bad_once
        if bad_once:
            bad_once = False
            return "raise 40"  # Legal in the engine, outside this action abstraction.
        last_menu = next(
            line for line in reversed(messages) if line.startswith("Supported actions:")
        )
        return "check" if "check" in last_menu else "call"

    result = PLAY.play_saved_spot_hand(
        initial, policy, default_rng(19), read=read, write=messages.append
    )
    assert result is not None and result.terminal and result.dealer is not None
    assert len(result.dealer.board) == 5
    assert sum(result.dealer.stacks) == 400
    assert sum(result.dealer.net_payoffs) == 0
    assert any("Unsupported action for this saved spot" in line for line in messages)
    before_result = "\n".join(messages).split("HAND RESULT")[0]
    assert bot_cards not in before_result
    assert "Bot cards: [hidden]" in before_result
    assert "Showdown:" in messages


def test_missing_or_tampered_saved_bytes_rejected(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    target = ROOT / OWN_PATH / "study/path02/80000000-average.json.gz"
    original = Path.read_bytes

    def tampered(path: Path) -> bytes:
        value = original(path)
        return value + b"altered" if path == target else value

    monkeypatch.setattr(Path, "read_bytes", tampered)
    with pytest.raises(ArithmeticError, match="archive member changed"):
        load_pr137_dry_a(ROOT)


def test_missing_archive_record_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    target = ROOT / OWN_PATH / "study/path02/summary.json"
    original = Path.read_bytes

    def missing(path: Path) -> bytes:
        if path == target:
            raise FileNotFoundError("missing published path summary")
        return original(path)

    monkeypatch.setattr(Path, "read_bytes", missing)
    with pytest.raises(FileNotFoundError, match="missing published path summary"):
        load_pr137_dry_a(ROOT)


def test_baseline_mode_still_rejects_invalid_stack_and_spot_customization() -> None:
    with pytest.raises(SystemExit) as invalid_stack:
        PLAY.main(["--stack", "1"])
    assert invalid_stack.value.code == 2
    with pytest.raises(SystemExit) as unsupported_stack:
        PLAY.main(["--mode", "saved-spot", "--stack", "200"])
    assert unsupported_stack.value.code == 2
