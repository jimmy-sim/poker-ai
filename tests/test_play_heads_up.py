"""Human input, observation privacy and complete engine-backed practice games."""

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

import pytest
from numpy.random import default_rng

from poker_ai.cards import Deck, format_card
from poker_ai.engine import Action, ActionKind, Observation, new_hand
from poker_ai.evaluation.baselines import Baseline
from poker_ai.training.no_limit import NoLimitRules


def load_play() -> ModuleType:
    path = Path(__file__).resolve().parents[1] / "scripts/play_heads_up.py"
    spec = importlib.util.spec_from_file_location("terminal_play", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


play = load_play()


@pytest.mark.parametrize(
    "text", ["", "check", "call extra", "raise x", "raise 3", "raise 201", "fold 2"]
)
def test_rejects_illegal_input(text: str) -> None:
    state = new_hand((200, 200), Deck(), button=0)
    with pytest.raises(ValueError):
        play.parse_action(text, state.legal_actions)


def test_raise_means_total_street_commitment_and_short_all_in() -> None:
    state = new_hand((200, 200), Deck(), button=0)
    action = play.parse_action("raise 6", state.legal_actions)
    raised = state.apply(action)
    assert raised.street_commitments[0] == 6
    assert raised.history[-1].chips_paid == 5
    short = new_hand((3, 200), Deck(), button=0)
    assert play.parse_action("raise 3", short.legal_actions) == Action(
        ActionKind.RAISE_TO, 3
    )


def test_hidden_cards_and_observation_only_bot_at_showdown() -> None:
    state = new_hand((200, 200), Deck.shuffled(default_rng(7)), button=0)
    messages: list[str] = []
    expected_bot = " ".join(map(format_card, state.hole_cards[1]))
    observations: list[Observation] = []

    class Spy(Baseline):
        def act(self, observation: Observation, **kwargs: object) -> Action:
            assert type(observation) is Observation
            assert observation.hole_cards == state.hole_cards[1]
            observations.append(observation)
            assert expected_bot not in "\n".join(messages)
            return Action(
                ActionKind.CHECK
                if observation.legal_actions and observation.legal_actions.can_check
                else ActionKind.CALL
            )

    actions = iter(["bad", "call", "check", "check", "check"])
    result = play.play_hand(
        state,
        Spy("always_call", NoLimitRules()),
        default_rng(9),
        episode_seed=7,
        read=lambda _: next(actions),
        write=messages.append,
    )
    assert result is not None and result.terminal and len(result.board) == 5
    assert observations
    assert sum(result.net_payoffs) == 0
    assert "Showdown:" in messages and expected_bot in "\n".join(messages)


def test_fold_does_not_reveal_bot_and_chips_settle() -> None:
    state = new_hand((200, 200), Deck.shuffled(default_rng(7)), button=0)
    messages: list[str] = []
    result = play.play_hand(
        state,
        Baseline("always_call", NoLimitRules()),
        default_rng(9),
        episode_seed=7,
        read=lambda _: "fold",
        write=messages.append,
    )
    assert result is not None and result.terminal
    assert result.net_payoffs == (-1, 1)
    assert "Showdown:" not in messages
    assert cards_text(state.hole_cards[1]) not in "\n".join(messages)


def cards_text(values: tuple[int, ...]) -> str:
    return " ".join(map(format_card, values))


@pytest.mark.parametrize("exception", [EOFError, KeyboardInterrupt])
def test_quiet_interrupt(exception: type[BaseException]) -> None:
    def read(_: str) -> str:
        raise exception()

    messages: list[str] = []
    play.run(read=read, write=messages.append)
    assert "unfinished hand discarded" in messages[-1]


def test_repeat_hands_resets_stacks_alternates_button_and_reproduces() -> None:
    def session() -> list[str]:
        inputs = iter(["fold", "y", "fold", "n"])
        output: list[str] = []
        play.run(kind="always_call", read=lambda _: next(inputs), write=output.append)
        return output

    messages = session()
    assert messages == session()
    assert any("Hand 1 | Button / small blind: you" in line for line in messages)
    assert any("Hand 2 | Button / small blind: bot" in line for line in messages)
    assert sum("Final stacks: you" in line for line in messages) == 2


def test_cli_validation_and_explicit_quit() -> None:
    with pytest.raises(SystemExit) as error:
        play.main(["--stack", "1"])
    assert error.value.code == 2
    messages: list[str] = []
    play.run(read=lambda _: "quit", write=messages.append)
    assert not any("Payouts:" in line for line in messages)


def test_all_in_runs_board_and_reports_uncalled_return() -> None:
    state = new_hand((200, 20), Deck.shuffled(default_rng(12)), button=0)
    messages: list[str] = []
    result = play.play_hand(
        state,
        Baseline("always_call", NoLimitRules(stacks=(200, 20), button=0)),
        default_rng(9),
        episode_seed=12,
        read=lambda _: "raise 200",
        write=messages.append,
    )
    assert result is not None and result.terminal and len(result.board) == 5
    assert result.uncalled_returns[0] == 180
    assert sum(result.stacks) == 220
    assert "Showdown:" in messages


def test_help_and_bad_input_leave_same_action_available() -> None:
    state = new_hand((200, 200), Deck(), button=0)
    inputs = iter(["help", "check", "quit"])
    output: list[str] = []
    result = play.play_hand(
        state,
        Baseline("always_call", NoLimitRules()),
        default_rng(9),
        episode_seed=7,
        read=lambda _: next(inputs),
        write=output.append,
    )
    assert result is None
    assert sum("Pot: 3 |" in line for line in output) == 3
    assert not state.history
