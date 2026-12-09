"""Local baseline hands or an explicitly restricted saved-policy turn spot."""

from __future__ import annotations

import argparse
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from numpy.random import Generator, SeedSequence, default_rng
from practice_session_history import SessionHistory

from poker_ai.cards import Deck, format_card
from poker_ai.engine import Action, ActionKind, HoldemState, LegalActions, new_hand
from poker_ai.evaluation.baselines import Baseline, Kind
from poker_ai.evaluator import evaluate_best
from poker_ai.training.holdem import exact_information
from poker_ai.training.no_limit import NoLimitRules

if TYPE_CHECKING:
    from saved_policy_capability.spot import SavedSpotPolicy

    from poker_ai.postflop.game import SpotState


def cards(values: tuple[int, ...]) -> str:
    return " ".join(format_card(card) for card in values) or "(none)"


def parse_action(text: str, legal: LegalActions) -> Action:
    """Parse concrete engine actions, including inclusive street-total raises."""
    parts = text.lower().split()
    if not parts:
        raise ValueError("Enter fold, check, call, or raise N.")
    name = parts[0]
    if name in ("raise", "raise_to") and len(parts) == 2:
        try:
            amount = int(parts[1])
        except ValueError:
            raise ValueError("Raise amount must be a whole number.") from None
        if (
            legal.min_raise_to is None
            or legal.max_raise_to is None
            or not legal.min_raise_to <= amount <= legal.max_raise_to
        ):
            raise ValueError("Raise is outside the displayed legal bounds.")
        return Action(ActionKind.RAISE_TO, amount)
    if len(parts) != 1:
        raise ValueError("Use raise N, where N is your total commitment this street.")
    if name == "fold" and legal.can_fold:
        return Action(ActionKind.FOLD)
    if name == "check" and legal.can_check:
        return Action(ActionKind.CHECK)
    if name == "call" and legal.call_amount > 0:
        return Action(ActionKind.CALL)
    raise ValueError("That action is not available; see the legal actions above.")


def describe(action: Action) -> str:
    return (
        f"raise to {action.amount}"
        if action.kind == ActionKind.RAISE_TO
        else action.kind.value
    )


@dataclass(frozen=True)
class SavedDecisionReview:
    """Public decision context and authenticated row captured when the bot acts."""

    street: str
    board: tuple[int, ...]
    actions: tuple[Action, ...]
    probabilities: tuple[float, ...]
    sampled: Action


def show_saved_decisions(
    decisions: Sequence[SavedDecisionReview], write: Callable[[str], None]
) -> None:
    """Describe saved strategy frequencies, without claiming action values."""
    write("\n" + "-" * 64)
    write("SAVED POLICY DECISION REVIEW")
    write(
        "These are saved strategy probabilities; a less-likely sampled "
        "action is not automatically a mistake."
    )
    if not decisions:
        write("The bot made no decisions in this hand.")
    for number, decision in enumerate(decisions, start=1):
        write(f"Decision {number} | {decision.street} | Board: {cards(decision.board)}")
        highest = max(decision.probabilities)
        for action, probability in zip(
            decision.actions, decision.probabilities, strict=True
        ):
            labels = []
            if action == decision.sampled:
                labels.append("sampled")
            if probability == highest:
                labels.append("highest probability")
            suffix = f" | {', '.join(labels)}" if labels else ""
            write(f"  {describe(action)}: {probability:.6%}{suffix}")
    write("-" * 64)


def show_state(state: HoldemState, write: Callable[[str], None]) -> None:
    obs = state.observe(0)
    write("\n" + "-" * 64)
    who = "YOUR TURN" if state.actor == 0 else "BOT TURN"
    write(f"Move {len(state.history) + 1} | {who}")
    write(f"{obs.street.name} | Board: {cards(obs.board)}")
    write(f"Your cards: {cards(obs.hole_cards)} | Bot cards: [hidden]")
    write(f"Pot: {obs.pot} | Behind: you {obs.stacks[0]}, bot {obs.stacks[1]}")
    write(
        f"Street commitments: you {obs.street_commitments[0]}, "
        f"bot {obs.street_commitments[1]}"
    )


def menu(legal: LegalActions) -> str:
    options = ["fold"] if legal.can_fold else []
    if legal.can_check:
        options.append("check")
    if legal.call_amount:
        options.append(f"call ({legal.call_amount} chips)")
    if legal.min_raise_to is not None:
        options.append(f"raise N ({legal.min_raise_to}..{legal.max_raise_to})")
    return "Legal: " + ", ".join(options) + "; help; quit"


def finish(state: HoldemState, write: Callable[[str], None]) -> None:
    write("\n" + "=" * 64)
    write(f"HAND RESULT | Hand finished | Board: {cards(state.board)}")
    if not any(state.folded):
        write("Showdown:")
        for seat, label in ((0, "You"), (1, "Bot")):
            rank = evaluate_best(state.hole_cards[seat] + state.board)
            write(f"{label}: {cards(state.hole_cards[seat])} | {rank.category.name}")
    else:
        folded = "You" if state.folded[0] else "Bot"
        write(f"{folded} folded. Bot cards stay hidden.")
    write(f"Payouts: you {state.payouts[0]}, bot {state.payouts[1]}")
    write(
        f"Uncalled returns: you {state.uncalled_returns[0]}, "
        f"bot {state.uncalled_returns[1]}"
    )
    write(f"Final stacks: you {state.stacks[0]}, bot {state.stacks[1]}")
    write(f"Net chips: you {state.net_payoffs[0]:+d}, bot {state.net_payoffs[1]:+d}")
    write("=" * 64)


def play_hand(
    state: HoldemState,
    bot: Baseline,
    rng: Generator,
    *,
    episode_seed: int,
    read: Callable[[str], str] = input,
    write: Callable[[str], None] = print,
) -> HoldemState | None:
    while not state.terminal:
        show_state(state, write)
        if state.actor == 0:
            write(menu(state.legal_actions))
            try:
                text = read("Your action > ").strip()
            except (EOFError, KeyboardInterrupt):
                write("\nSession ended; unfinished hand discarded.")
                return None
            if text.lower() in ("q", "quit", "exit"):
                write("Session ended; unfinished hand discarded.")
                return None
            if text.lower() in ("help", "?"):
                write(
                    "Raise N means TOTAL chips committed this street, not extra chips."
                )
                continue
            try:
                action = parse_action(text, state.legal_actions)
            except ValueError as error:
                write(str(error))
                continue
            label = "You"
        else:
            # The bot receives only its own cards and public information.
            action = bot.act(state.observe(1), rng=rng, episode_seed=episode_seed)
            label = "Bot"
        state = state.apply(action)
        write(f"{label}: {describe(action)}")
    finish(state, write)
    return state


def run(
    *,
    seed: int = 7,
    stack: int = 200,
    kind: Kind = "tight_aggressive",
    read: Callable[[str], str] = input,
    write: Callable[[str], None] = print,
    history: SessionHistory | None = None,
) -> None:
    if seed < 0 or stack < 2:
        raise ValueError("Use a nonnegative seed and at least 2 chips per seat.")
    deal_seed, bot_seed = SeedSequence(seed).spawn(2)
    deal_rng, bot_rng = default_rng(deal_seed), default_rng(bot_seed)
    write(f"Heads-up practice | baseline bot: {kind} | seed: {seed}")
    write("No trained research policy is loaded. Simulation chips only.")
    write(f"Blinds 1/2; stacks RESET to {stack} each hand; button alternates.")
    write("You are seat 0. Type help for raise sizing or quit to exit.")
    number, total = 1, 0
    while True:
        button = (number - 1) % 2
        displayed: list[str] = []

        def hand_write(line: str, captured: list[str] = displayed) -> None:
            if history is not None:
                captured.append(line)
            write(line)

        hand_write("\n" + "=" * 64)
        hand_write("NEW HAND | stacks reset")
        hand_write(
            f"Hand {number} | Button / small blind: {'you' if button == 0 else 'bot'}"
        )
        state = new_hand((stack, stack), Deck.shuffled(deal_rng), button=button)
        bot = Baseline(kind, NoLimitRules(stacks=(stack, stack), button=button))
        result = play_hand(
            state, bot, bot_rng, episode_seed=seed, read=read, write=hand_write
        )
        if result is None:
            if history is not None:
                write("Unfinished hand was not saved.")
            return
        if history is not None:
            try:
                history.append_completed(
                    mode="baseline",
                    identity=f"{kind}, stack {stack}",
                    seed=seed,
                    hand_number=number,
                    displayed=displayed,
                )
            except OSError as error:
                write(f"History save failed: {error}. Session ended.")
                return
            write(f"Saved completed hand {number} to {history.path}")
        total += result.net_payoffs[0]
        write(f"Session net: {total:+d} chips (practice only; not a strength estimate)")
        while True:
            try:
                answer = read("Another reset-stack hand? [y/n] > ").strip().lower()
            except (EOFError, KeyboardInterrupt):
                write("\nThanks for playing.")
                return
            if answer in ("n", "no", "q", "quit", "exit", ""):
                return
            if answer in ("y", "yes"):
                break
            write("Enter y or n.")
        number += 1


def play_saved_spot_hand(
    state: SpotState,
    policy: SavedSpotPolicy,
    rng: Generator,
    *,
    review: list[SavedDecisionReview] | None = None,
    read: Callable[[str], str] = input,
    write: Callable[[str], None] = print,
) -> SpotState | None:
    """Play only actions in the authenticated finite spot's concrete menu."""
    from saved_policy_capability.spot import (
        UnsupportedSpotState,
        observation_actions,
    )

    while not state.terminal:
        dealer = state.dealer
        if dealer is None:
            raise UnsupportedSpotState("spot chance deal is incomplete")
        show_state(dealer, write)
        observation = dealer.observe(state.actor)
        concrete = observation_actions(
            observation, policy.spot.rules.action_abstraction
        )
        if tuple(code for code, _ in concrete) != state.actions:
            raise UnsupportedSpotState("spot action menu differs from saved tree")
        if state.actor == 0:
            options = [
                f"raise {action.amount}"
                if action.kind == ActionKind.RAISE_TO
                else action.kind.value
                for _, action in concrete
            ]
            write("Supported actions: " + ", ".join(options) + "; help; quit")
            try:
                text = read("Your action > ").strip()
            except (EOFError, KeyboardInterrupt):
                write("\nSession ended; unfinished spot discarded.")
                return None
            if text.lower() in ("q", "quit", "exit"):
                write("Session ended; unfinished spot discarded.")
                return None
            if text.lower() in ("help", "?"):
                write("Use only the exact supported action sizes shown above.")
                continue
            try:
                parsed = parse_action(text, dealer.legal_actions)
                chosen = next(code for code, action in concrete if action == parsed)
            except (ValueError, StopIteration):
                write("Unsupported action for this saved spot; use the menu above.")
                continue
            label = "You"
            action = parsed
        else:
            chosen, action = policy.action(observation, rng)
            if (chosen, action) not in concrete:
                raise UnsupportedSpotState("saved bot action is outside spot menu")
            if review is not None:
                codes, probabilities = policy.rows[exact_information(observation)]
                if codes != tuple(code for code, _ in concrete):
                    raise UnsupportedSpotState(
                        "saved review row differs from action menu"
                    )
                review.append(
                    SavedDecisionReview(
                        street=observation.street.name,
                        board=observation.board,
                        actions=tuple(item for _, item in concrete),
                        probabilities=probabilities,
                        sampled=action,
                    )
                )
            label = "Research policy"
        state = state.child(chosen)
        write(f"{label}: {describe(action)}")
    assert state.dealer is not None
    finish(state.dealer, write)
    return state


def run_saved_spot(
    *,
    seed: int = 7,
    spot_name: str = "dry-a",
    explain_limit: bool = True,
    read: Callable[[str], str] = input,
    write: Callable[[str], None] = print,
    history: SessionHistory | None = None,
) -> None:
    """Repeat one selected qualified turn spot with independent RNG streams."""
    from saved_policy_capability.spot import deal_supported_spot, load_pr137_spot

    if seed < 0:
        raise ValueError("Use a nonnegative seed.")
    write(f"Loading {spot_name} saved policy; verifying published archive...")
    policy = load_pr137_spot(Path(__file__).resolve().parents[1], spot_name)
    spot = policy.spot
    deal_seed, policy_seed = SeedSequence(seed).spawn(2)
    deal_rng, policy_rng = default_rng(deal_seed), default_rng(policy_seed)
    write("Restricted-spot research-policy play | simulation chips only")
    write(f"PR #137 DCFR(1.5,0,2), 80m average, known {spot_name} | seed {seed}")
    if explain_limit:
        write("Turn-start finite spot; this is not a full-game trained agent.")
    write(f"Board: {cards(spot.board)} | pot {spot.pot} | behind {spot.stacks}")
    write(
        "Action abstraction: pot-size raise and all-in when legal; "
        "no arbitrary raise sizes."
    )
    for seat, hands in enumerate(spot.ranges):
        displayed = ", ".join(
            f"{cards(hand.cards)} (weight {hand.weight:g})" for hand in hands
        )
        write(f"{'Your' if seat == 0 else 'Bot'} public range: {displayed}")
    number = 1
    while True:
        hand_lines: list[str] = []

        def hand_write(line: str, captured: list[str] = hand_lines) -> None:
            if history is not None:
                captured.append(line)
            write(line)

        hand_write("\n" + "=" * 64)
        hand_write(f"SUPPORTED SPOT {number} | stacks reset | bot cards hidden")
        state = deal_supported_spot(spot, deal_rng)
        review: list[SavedDecisionReview] = []
        result = play_saved_spot_hand(
            state, policy, policy_rng, review=review, read=read, write=hand_write
        )
        if result is None:
            if history is not None:
                write("Unfinished hand was not saved.")
            return
        if history is not None:
            review_lines: list[str] = []
            show_saved_decisions(review, review_lines.append)
            try:
                history.append_completed(
                    mode="saved-spot",
                    identity=spot_name,
                    seed=seed,
                    hand_number=number,
                    displayed=hand_lines,
                    review=review_lines,
                )
            except OSError as error:
                write(f"History save failed: {error}. Session ended.")
                return
            write(f"Saved completed hand {number} to {history.path}")
        while True:
            try:
                answer = read("Review bot decisions? [y/n] > ").strip().lower()
            except (EOFError, KeyboardInterrupt):
                write("\nThanks for playing.")
                return
            if answer in ("y", "yes"):
                show_saved_decisions(review, write)
                break
            if answer in ("n", "no", ""):
                break
            if answer in ("q", "quit", "exit"):
                return
            write("Enter y or n.")
        write("This practice result is not a poker-strength estimate.")
        while True:
            try:
                answer = read("Another supported-spot deal? [y/n] > ").strip().lower()
            except (EOFError, KeyboardInterrupt):
                write("\nThanks for playing.")
                return
            if answer in ("n", "no", "q", "quit", "exit", ""):
                return
            if answer in ("y", "yes"):
                break
            write("Enter y or n.")
        number += 1


def run_entry_menu(
    *,
    seed: int = 7,
    read: Callable[[str], str] = input,
    write: Callable[[str], None] = print,
    history: SessionHistory | None = None,
) -> None:
    """Choose an existing authenticated spot or baseline without loading policies."""
    from saved_policy_capability.spot import SPOTS

    names = ("dry-a", "wet-a", "dry-b", "wet-b")
    write("Poker practice | choose a game")
    write(
        "Saved DCFR strategies cover restricted turn/river spots, "
        "not a trained full-game agent."
    )
    for number, name in enumerate(names, start=1):
        write(
            f"{number}. {name.replace('-', ' ').title()} | "
            f"turn board {cards(SPOTS[name].board)} | "
            "pot 36, 182 chips behind each"
        )
    write("5. Baseline play | complete heads-up hands, stacks reset")
    write("6. Quit")
    while True:
        try:
            answer = read("Choose 1-6 > ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            write("\nMenu closed.")
            return
        if answer in ("6", "q", "quit", "exit"):
            write("Menu closed.")
            return
        if answer == "5":
            run(seed=seed, read=read, write=write, history=history)
            return
        if answer in ("1", "2", "3", "4"):
            run_saved_spot(
                seed=seed,
                spot_name=names[int(answer) - 1],
                explain_limit=False,
                read=read,
                write=write,
                history=history,
            )
            return
        write("Choose 1, 2, 3, 4, 5, or 6.")


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--mode", choices=("baseline", "saved-spot", "menu"), default="baseline"
    )
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument(
        "--save",
        action="store_true",
        help="save completed hands to a unique local text file",
    )
    parser.add_argument(
        "--spot",
        choices=("dry-a", "wet-a", "dry-b", "wet-b"),
        help="one PR #137 known turn spot; saved-spot mode only",
    )
    parser.add_argument("--stack", type=int, help="baseline reset stack, in chips")
    parser.add_argument(
        "--bot",
        choices=("tight_aggressive", "always_call", "random"),
        default=None,
        help="fixed baseline, not the trained research agent",
    )
    args = parser.parse_args(argv)
    if args.seed < 0 or (args.stack is not None and args.stack < 2):
        parser.error("--seed must be nonnegative and --stack must be at least 2")
    if args.mode == "menu" and (
        args.spot is not None or args.stack is not None or args.bot is not None
    ):
        parser.error("--spot, --stack, and --bot need an explicit play mode")
    if args.mode == "saved-spot" and (args.stack is not None or args.bot is not None):
        parser.error("--stack and --bot apply only to baseline mode")
    if args.mode == "baseline" and args.spot is not None:
        parser.error("--spot applies only to saved-spot mode")
    try:
        history = SessionHistory.create() if args.save else None
    except OSError as error:
        parser.error(f"cannot create local history: {error}")
    if history is not None:
        print(f"Saving completed hands to: {history.path}")
    try:
        if args.mode == "menu":
            run_entry_menu(seed=args.seed, history=history)
        elif args.mode == "saved-spot":
            try:
                run_saved_spot(
                    seed=args.seed, spot_name=args.spot or "dry-a", history=history
                )
            except (ArithmeticError, ValueError, FileNotFoundError) as error:
                parser.error(f"saved spot unavailable: {error}")
        else:
            run(
                seed=args.seed,
                stack=200 if args.stack is None else args.stack,
                kind="tight_aggressive" if args.bot is None else args.bot,
                history=history,
            )
    finally:
        if history is not None:
            try:
                history.close()
            except OSError as error:
                parser.error(f"local history could not be closed: {error}")


if __name__ == "__main__":
    main()
