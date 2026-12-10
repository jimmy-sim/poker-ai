"""Exact weighted turn or river showdown for a closed heads-up call-or-fold.

All EVs are incremental hero chips at the decision. Earlier contributions are
sunk: fold is zero; call wins P on a win, loses C on a loss, and receives
(P-C)/2 on a tie, where P is the contestable pot before the call. This equals
equity * (P+C) - C with equity = Pr(win) + Pr(tie)/2.
"""

from __future__ import annotations

import argparse
import json
import math
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

from poker_ai.cards import cards_to_mask, format_card, parse_card
from poker_ai.evaluator import evaluate_best

EV_TOLERANCE_CHIPS = 1e-9


@dataclass(frozen=True, slots=True)
class WeightedCombo:
    cards: tuple[int, int]
    weight: float


@dataclass(frozen=True, slots=True)
class RiverCallResult:
    street: str
    legal_worlds: int
    input_combinations: int
    legal_combinations: int
    blocked_combinations: int
    blocked_hands: tuple[str, ...]
    input_mass: float
    legal_mass: float
    blocked_mass: float
    surviving_mass_fraction: float
    win_probability: float
    tie_probability: float
    loss_probability: float
    equity: float
    break_even_equity: float
    call_ev_chips: float
    fold_ev_chips: float
    difference_chips: float
    decision: str


def _weight(value: object) -> float:
    if type(value) not in (int, float):
        raise ValueError("range weight must be a finite nonnegative number")
    weight = float(cast(int | float, value))
    if not math.isfinite(weight) or weight < 0:
        raise ValueError("range weight must be a finite nonnegative number")
    return weight


def _combos(entries: object) -> tuple[WeightedCombo, ...]:
    if not isinstance(entries, list) or not entries:
        raise ValueError("range must contain at least one physical combination")
    result: list[WeightedCombo] = []
    seen: set[tuple[int, int]] = set()
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) != {"cards", "weight"}:
            raise ValueError("each range entry needs exactly cards and weight")
        raw = entry["cards"]
        if not isinstance(raw, list) or len(raw) != 2:
            raise ValueError("range cards must be a two-card list")
        first, second = parse_card(raw[0]), parse_card(raw[1])
        cards = (min(first, second), max(first, second))
        cards_to_mask(cards)
        if cards in seen:
            raise ValueError("duplicate physical opponent combination")
        seen.add(cards)
        result.append(WeightedCombo((cards[0], cards[1]), _weight(entry["weight"])))
    return tuple(result)


def parse_range_text(text: str) -> tuple[WeightedCombo, ...]:
    """Parse `QcQd:2,AsAh:1`; cards are canonical, physical and unordered."""
    entries: list[dict[str, Any]] = []
    for item in text.split(","):
        pieces = item.strip().split(":")
        if len(pieces) != 2 or len(pieces[0]) != 4:
            raise ValueError("range syntax is two cards, colon, weight per entry")
        try:
            weight = float(pieces[1])
        except ValueError as error:
            raise ValueError("range weight is not numeric") from error
        entries.append({"cards": [pieces[0][:2], pieces[0][2:]], "weight": weight})
    return _combos(entries)


def load_range_file(path: Path) -> tuple[WeightedCombo, ...]:
    """Read the project's physical-combo cards/weight entry shape locally."""
    raw = json.loads(path.read_text())
    if not isinstance(raw, dict) or set(raw) != {"hands"}:
        raise ValueError('range file must contain exactly a "hands" list')
    return _combos(raw["hands"])


def analyze_river_call(
    hero: Sequence[int],
    board: Sequence[int],
    pot: float,
    call: float,
    opponent_range: tuple[WeightedCombo, ...],
) -> RiverCallResult:
    """Enumerate specified showdown combos and legal rivers without sampling.

    Assumes the caller has independently established one contestable heads-up
    pot, an all-in call that closes betting, and chip-EV utility. P includes the
    opponent's matched all-in contribution but excludes hero's pending call C.
    The opponent range is conditional on reaching this betting decision.
    """
    if len(hero) != 2 or len(board) not in (4, 5):
        raise ValueError(
            "require exactly two hero cards and a four- or five-card board"
        )
    board_cards = tuple(board)
    known = tuple(hero) + board_cards
    cards_to_mask(known)
    if not all(
        type(amount) in (int, float) and math.isfinite(amount) for amount in (pot, call)
    ):
        raise ValueError("pot and call must be finite chip amounts")
    if pot <= 0 or call <= 0 or pot < call:
        raise ValueError("require positive pot/call and current pot at least the call")
    if not math.isfinite(pot + call):
        raise ValueError("contestable pot after calling must be finite")
    if not opponent_range:
        raise ValueError("explicit opponent range is required")
    known_cards = set(known)
    legal: list[WeightedCombo] = []
    blocked: list[WeightedCombo] = []
    seen: set[tuple[int, int]] = set()
    for combo in opponent_range:
        if len(combo.cards) != 2:
            raise ValueError("opponent combination must have exactly two cards")
        cards_to_mask(combo.cards)
        key = (min(combo.cards), max(combo.cards))
        if key in seen:
            raise ValueError("duplicate physical opponent combination")
        seen.add(key)
        _weight(combo.weight)
        (blocked if known_cards.intersection(combo.cards) else legal).append(combo)
    try:
        input_mass = math.fsum(combo.weight for combo in opponent_range)
        legal_mass = math.fsum(combo.weight for combo in legal)
        blocked_mass = math.fsum(combo.weight for combo in blocked)
    except OverflowError as error:
        raise ValueError("range weight sum must be finite") from error
    if not math.isfinite(input_mass) or not math.isfinite(legal_mass):
        raise ValueError("range weight sum must be finite")
    if legal_mass <= 0:
        raise ValueError(
            "no positive legal opponent range mass remains after card removal"
        )
    street = "turn" if len(board_cards) == 4 else "river"
    worlds = 0
    win = tie = loss = 0.0
    for combo in legal:
        rivers: tuple[int | None, ...] = (
            tuple(
                card
                for card in range(52)
                if card not in known_cards and card not in combo.cards
            )
            if street == "turn"
            else (None,)
        )
        worlds += len(rivers)
        hand_win = hand_tie = hand_loss = 0
        for river in rivers:
            final_board = board_cards if river is None else board_cards + (river,)
            hero_rank = evaluate_best(tuple(hero) + final_board)
            opponent_rank = evaluate_best(combo.cards + final_board)
            if hero_rank > opponent_rank:
                hand_win += 1
            elif hero_rank == opponent_rank:
                hand_tie += 1
            else:
                hand_loss += 1
        # Each conditional hand has total mass weight, split uniformly among
        # only its legal rivers; outcome counts do not reweight that hand.
        win += combo.weight * hand_win / len(rivers)
        tie += combo.weight * hand_tie / len(rivers)
        loss += combo.weight * hand_loss / len(rivers)
    win_p, tie_p, loss_p = (mass / legal_mass for mass in (win, tie, loss))
    equity = win_p + tie_p / 2
    break_even = call / (pot + call)
    call_ev = equity * (pot + call) - call
    decision = (
        "call"
        if call_ev > EV_TOLERANCE_CHIPS
        else "fold"
        if call_ev < -EV_TOLERANCE_CHIPS
        else "indifferent within tolerance"
    )
    return RiverCallResult(
        street,
        worlds,
        len(opponent_range),
        len(legal),
        len(blocked),
        tuple("".join(format_card(card) for card in combo.cards) for combo in blocked),
        input_mass,
        legal_mass,
        blocked_mass,
        legal_mass / input_mass,
        win_p,
        tie_p,
        loss_p,
        equity,
        break_even,
        call_ev,
        0.0,
        call_ev,
        decision,
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hero", nargs=2, required=True, metavar="CARD")
    parser.add_argument("--board", nargs="+", required=True, metavar="CARD")
    parser.add_argument("--pot", required=True, type=float, metavar="CHIPS")
    parser.add_argument("--call", required=True, type=float, metavar="CHIPS")
    ranges = parser.add_mutually_exclusive_group(required=True)
    ranges.add_argument("--range", dest="range_text", help="e.g. QcQd:2,AsAh:1")
    ranges.add_argument(
        "--range-file",
        type=Path,
        help='JSON {"hands":[{"cards":["Qc","Qd"],"weight":2}]}',
    )
    parser.add_argument(
        "--single-pot-chip-ev",
        action="store_true",
        required=True,
        help=(
            "affirm heads-up, one matched pot, no side pot, betting closes, "
            "and chip EV only"
        ),
    )
    args = parser.parse_args(argv)
    try:
        hero = tuple(parse_card(card) for card in args.hero)
        board = tuple(parse_card(card) for card in args.board)
        opponent_range = (
            load_range_file(args.range_file)
            if args.range_file is not None
            else parse_range_text(args.range_text)
        )
        result = analyze_river_call(hero, board, args.pot, args.call, opponent_range)
    except (OSError, ValueError, TypeError) as error:
        parser.error(str(error))
    print("Offline heads-up turn/river call/fold; chip EV, no range inference")
    print(
        f"Street: {result.street}; legal opponent-hand/river worlds: "
        f"{result.legal_worlds}"
    )
    print(
        f"Range: {result.legal_combinations} legal / "
        f"{result.input_combinations} supplied combinations; "
        f"{result.blocked_combinations} blocked"
    )
    if result.blocked_hands:
        print("Blocked hands: " + ", ".join(result.blocked_hands))
    print(
        f"Range mass: input {result.input_mass:.9g}, "
        f"legal {result.legal_mass:.9g}, blocked {result.blocked_mass:.9g}; "
        f"surviving {result.surviving_mass_fraction:.6%}, normalized legal mass 1"
    )
    print(
        f"Win {result.win_probability:.6%}  Tie {result.tie_probability:.6%}  "
        f"Loss {result.loss_probability:.6%}"
    )
    print(
        f"Equity (ties count half) {result.equity:.6%}; "
        f"break-even {result.break_even_equity:.6%}"
    )
    print(
        f"Incremental chips: fold EV {result.fold_ev_chips:.6f}; "
        f"call EV {result.call_ev_chips:.6f}; "
        f"call - fold {result.difference_chips:+.6f}"
    )
    print(
        f"Decision under supplied range: {result.decision} "
        "(absolute EV tolerance 1e-9 chip)"
    )
    print(
        "P is the current contestable pot before calling, including the matched "
        "opponent bet; C is the additional call. Earlier chips are sunk. "
        "No ICM or general strategy claim."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
