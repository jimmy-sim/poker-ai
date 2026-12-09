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
    if str(path.parent) not in sys.path:
        sys.path.insert(0, str(path.parent))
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


@pytest.mark.parametrize(
    ("choice", "name", "board"),
    (
        ("1", "dry-a", "4c Ks 9d Ts"),
        ("2", "wet-a", "7s 9h 6s 2s"),
        ("3", "dry-b", "5c 8s Jh 9c"),
        ("4", "wet-b", "Ad Kc Jd 9s"),
    ),
)
def test_entry_menu_routes_one_spot_without_preloading(
    choice: str, name: str, board: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    routed: list[dict[str, object]] = []

    def selected(**kwargs: object) -> None:
        routed.append(kwargs)

    monkeypatch.setattr(play, "run_saved_spot", selected)
    output: list[str] = []
    play.run_entry_menu(seed=19, read=lambda _: choice, write=output.append)
    assert len(routed) == 1
    assert routed[0]["spot_name"] == name
    assert routed[0]["seed"] == 19
    assert routed[0]["explain_limit"] is False
    assert any(board in line for line in output)
    assert sum("not a trained full-game agent" in line for line in output) == 1


def test_entry_menu_baseline_settles_and_invalid_choice_reprompts() -> None:
    answers = iter(("bad", "5", "fold", "n"))
    output: list[str] = []
    play.run_entry_menu(read=lambda _: next(answers), write=output.append)
    assert "Choose 1, 2, 3, 4, 5, or 6." in output
    assert any("HAND RESULT" in line for line in output)
    assert any("Net chips: you -1, bot +1" in line for line in output)
    assert any("Bot cards stay hidden" in line for line in output)


@pytest.mark.parametrize("answer", ("6", "quit"))
def test_entry_menu_quit_does_not_start_play(answer: str) -> None:
    output: list[str] = []
    play.run_entry_menu(read=lambda _: answer, write=output.append)
    assert output[-1] == "Menu closed."
    assert not any("NEW HAND" in line for line in output)


def test_entry_menu_eof_exits_cleanly() -> None:
    def eof(_: str) -> str:
        raise EOFError

    output: list[str] = []
    play.run_entry_menu(read=eof, write=output.append)
    assert output[-1] == "\nMenu closed."


def test_explicit_cli_modes_and_help_bypass_menu(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    calls: list[tuple[str, dict[str, object]]] = []

    def saved(**kwargs: object) -> None:
        calls.append(("saved", kwargs))

    def baseline(**kwargs: object) -> None:
        calls.append(("baseline", kwargs))

    def entry(**kwargs: object) -> None:
        calls.append(("menu", kwargs))

    monkeypatch.setattr(play, "run_saved_spot", saved)
    monkeypatch.setattr(play, "run", baseline)
    monkeypatch.setattr(play, "run_entry_menu", entry)
    play.main(["--mode", "saved-spot", "--spot", "wet-b", "--seed", "11"])
    play.main(["--mode", "baseline", "--bot", "always_call", "--stack", "40"])
    play.main(["--mode", "menu", "--seed", "12"])
    assert [mode for mode, _ in calls] == ["saved", "baseline", "menu"]
    assert calls[0][1]["spot_name"] == "wet-b"
    assert calls[0][1]["seed"] == 11
    assert calls[1][1]["stack"] == 40
    assert calls[2][1]["seed"] == 12
    with pytest.raises(SystemExit) as help_exit:
        play.main(["--help"])
    assert help_exit.value.code == 0
    assert "--spot" in capsys.readouterr().out
    with pytest.raises(SystemExit) as invalid:
        play.main(["--mode", "menu", "--spot", "dry-a"])
    assert invalid.value.code == 2
