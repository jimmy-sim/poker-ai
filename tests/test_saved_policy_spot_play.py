"""Real PR137 archive loading and restricted Terminal play boundaries."""

import dataclasses
import gzip
import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType

import pytest
from numpy.random import Generator, default_rng

from poker_ai.engine import Action, ActionKind, Observation
from poker_ai.training.holdem import exact_information

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

from play_heads_up import SavedDecisionReview  # noqa: E402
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


def test_review_marks_sampled_action_and_all_tied_highest_actions() -> None:
    decisions = [
        PLAY.SavedDecisionReview(
            street="TURN",
            board=(8, 47, 29, 35),
            actions=(
                Action(ActionKind.CHECK),
                Action(ActionKind.RAISE_TO, 36),
                Action(ActionKind.RAISE_TO, 182),
            ),
            probabilities=(0.4, 0.4, 0.2),
            sampled=Action(ActionKind.RAISE_TO, 182),
        ),
        PLAY.SavedDecisionReview(
            street="RIVER",
            board=(8, 47, 29, 35, 5),
            actions=(Action(ActionKind.FOLD), Action(ActionKind.CALL)),
            probabilities=(0.1, 0.9),
            sampled=Action(ActionKind.CALL),
        ),
    ]
    output: list[str] = []
    PLAY.show_saved_decisions(decisions, output.append)
    joined = "\n".join(output)
    assert "Decision 1 | TURN | Board: 4c Ks 9d Ts" in joined
    assert "Decision 2 | RIVER | Board:" in joined
    assert "raise to 36: 40.000000% | highest probability" in joined
    assert "raise to 182: 20.000000% | sampled" in joined
    assert "check: 40.000000% | highest probability" in joined
    assert "call: 90.000000% | sampled, highest probability" in joined
    assert joined.count("not automatically a mistake") == 1
    assert "Your cards:" not in joined and "Bot cards:" not in joined


def test_review_uses_acting_rows_without_changing_seeded_hand(
    policy: SavedSpotPolicy, monkeypatch: pytest.MonkeyPatch
) -> None:
    observed: list[Observation] = []
    original_action = SavedSpotPolicy.action

    def action(
        self: SavedSpotPolicy, observation: Observation, rng: Generator
    ) -> tuple[int, Action]:
        observed.append(observation)
        return original_action(self, observation, rng)

    def play(
        review: list[SavedDecisionReview] | None,
    ) -> tuple[object, list[str], object]:
        output: list[str] = []

        def read(_: str) -> str:
            supported = next(
                line
                for line in reversed(output)
                if line.startswith("Supported actions:")
            )
            return "check" if "check" in supported else "call"

        rng = default_rng(19)
        result = PLAY.play_saved_spot_hand(
            deal_supported_spot(policy.spot, default_rng(7)),
            policy,
            rng,
            review=review,
            read=read,
            write=output.append,
        )
        return result, output, rng.bit_generator.state

    plain = play(None)
    decisions: list[SavedDecisionReview] = []
    with monkeypatch.context() as patch:
        patch.setattr(SavedSpotPolicy, "action", action)
        reviewed = play(decisions)
    assert plain == reviewed
    assert len(decisions) == len(observed) >= 2
    for decision, observation in zip(decisions, observed, strict=True):
        codes, probabilities = policy.rows[exact_information(observation)]
        concrete = observation_actions(
            observation, policy.spot.rules.action_abstraction
        )
        assert decision.street == observation.street.name
        assert decision.board == observation.board
        assert decision.probabilities == probabilities
        assert decision.actions == tuple(action for _, action in concrete)
        assert tuple(code for code, _ in concrete) == codes
        assert decision.sampled in decision.actions
    review_output: list[str] = []
    PLAY.show_saved_decisions(decisions, review_output.append)
    for decision in decisions:
        assert f"Board: {PLAY.cards(decision.board)}" in "\n".join(review_output)
    assert "Your cards:" not in "\n".join(review_output)


@pytest.mark.parametrize("review_answer", ("y", "n"))
def test_completed_spot_offers_optional_review_and_repeat_prompt(
    policy: SavedSpotPolicy,
    monkeypatch: pytest.MonkeyPatch,
    review_answer: str,
) -> None:
    import saved_policy_capability.spot as spot_module

    monkeypatch.setattr(spot_module, "load_pr137_spot", lambda _root, _name: policy)
    output: list[str] = []
    prompts: list[str] = []

    def read(prompt: str) -> str:
        prompts.append(prompt)
        if prompt.startswith("Your action"):
            supported = next(
                line
                for line in reversed(output)
                if line.startswith("Supported actions:")
            )
            return "check" if "check" in supported else "call"
        if prompt.startswith("Review bot"):
            return review_answer
        return "n"

    PLAY.run_saved_spot(read=read, write=output.append)
    assert any("HAND RESULT" in line for line in output)
    assert prompts.count("Review bot decisions? [y/n] > ") == 1
    assert prompts.count("Another supported-spot deal? [y/n] > ") == 1
    assert any("SAVED POLICY DECISION REVIEW" in line for line in output) is (
        review_answer == "y"
    )


def test_fold_review_does_not_reveal_cards_and_aborted_hand_has_no_review(
    policy: SavedSpotPolicy, monkeypatch: pytest.MonkeyPatch
) -> None:
    import saved_policy_capability.spot as spot_module

    class RaiseFirstPolicy:
        spot = policy.spot
        rows = policy.rows

        def action(
            self, observation: Observation, _rng: Generator
        ) -> tuple[int, Action]:
            return next(
                (code, action)
                for code, action in observation_actions(
                    observation, self.spot.rules.action_abstraction
                )
                if action.kind == ActionKind.RAISE_TO
            )

    monkeypatch.setattr(
        spot_module, "load_pr137_spot", lambda _root, _name: RaiseFirstPolicy()
    )
    output: list[str] = []
    prompts: list[str] = []
    human_turns = 0

    def fold(prompt: str) -> str:
        nonlocal human_turns
        prompts.append(prompt)
        if prompt == "Your action > ":
            human_turns += 1
            return "check" if human_turns == 1 else "fold"
        return "y" if prompt.startswith("Review bot") else "n"

    PLAY.run_saved_spot(read=fold, write=output.append)
    assert "Review bot decisions? [y/n] > " in prompts
    assert "SAVED POLICY DECISION REVIEW" in output
    assert any("Bot cards stay hidden" in line for line in output)
    assert not any("Showdown:" in line for line in output)
    assert "Bot:" not in "\n".join(output)

    aborted: list[str] = []
    abort_prompts: list[str] = []

    def quit_now(prompt: str) -> str:
        abort_prompts.append(prompt)
        return "quit"

    PLAY.run_saved_spot(read=quit_now, write=aborted.append)
    assert "Review bot decisions? [y/n] > " not in abort_prompts
    assert not any("SAVED POLICY DECISION REVIEW" in line for line in aborted)


def test_eof_after_settlement_exits_without_review(
    policy: SavedSpotPolicy, monkeypatch: pytest.MonkeyPatch
) -> None:
    import saved_policy_capability.spot as spot_module

    monkeypatch.setattr(spot_module, "load_pr137_spot", lambda _root, _name: policy)
    output: list[str] = []
    prompts: list[str] = []

    def read(prompt: str) -> str:
        prompts.append(prompt)
        if prompt.startswith("Review bot"):
            raise EOFError
        supported = next(
            line for line in reversed(output) if line.startswith("Supported actions:")
        )
        return "check" if "check" in supported else "call"

    PLAY.run_saved_spot(read=read, write=output.append)
    assert "Review bot decisions? [y/n] > " in prompts
    assert any("HAND RESULT" in line for line in output)
    assert not any("SAVED POLICY DECISION REVIEW" in line for line in output)
    assert output[-1] == "\nThanks for playing."


def test_review_choice_preserves_seeded_repeat_deals(
    policy: SavedSpotPolicy, monkeypatch: pytest.MonkeyPatch
) -> None:
    import saved_policy_capability.spot as spot_module

    monkeypatch.setattr(spot_module, "load_pr137_spot", lambda _root, _name: policy)

    def session(review_answer: str) -> tuple[list[str], list[str]]:
        output: list[str] = []
        prompts: list[str] = []
        repeats = 0

        def read(prompt: str) -> str:
            nonlocal repeats
            prompts.append(prompt)
            if prompt.startswith("Your action"):
                supported = next(
                    line
                    for line in reversed(output)
                    if line.startswith("Supported actions:")
                )
                return "check" if "check" in supported else "call"
            if prompt.startswith("Review bot"):
                return review_answer
            repeats += 1
            return "y" if repeats == 1 else "n"

        PLAY.run_saved_spot(seed=7, read=read, write=output.append)
        return output, prompts

    shown, shown_prompts = session("y")
    declined, declined_prompts = session("n")
    assert shown_prompts.count("Review bot decisions? [y/n] > ") == 2
    assert declined_prompts.count("Review bot decisions? [y/n] > ") == 2
    assert sum(line.startswith("SUPPORTED SPOT") for line in shown) == 2
    assert sum(line.startswith("SUPPORTED SPOT") for line in declined) == 2

    def play_lines(lines: list[str]) -> list[str]:
        return [
            line
            for line in lines
            if line.startswith(("You:", "Research policy:", "Net chips:"))
        ]

    assert play_lines(shown) == play_lines(declined)


def test_eof_during_saved_spot_discards_hand_without_review(
    policy: SavedSpotPolicy, monkeypatch: pytest.MonkeyPatch
) -> None:
    import saved_policy_capability.spot as spot_module

    monkeypatch.setattr(spot_module, "load_pr137_spot", lambda _root, _name: policy)
    output: list[str] = []
    prompts: list[str] = []

    def read(prompt: str) -> str:
        prompts.append(prompt)
        raise EOFError

    PLAY.run_saved_spot(read=read, write=output.append)
    assert prompts == ["Your action > "]
    assert any("unfinished spot discarded" in line for line in output)
    assert not any("HAND RESULT" in line for line in output)
    assert not any("SAVED POLICY DECISION REVIEW" in line for line in output)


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
