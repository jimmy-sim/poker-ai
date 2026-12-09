"""Manual local Poker Now screenshot import; no game connection or move advice."""

from __future__ import annotations

import argparse
import copy
import json
import os
import re
import subprocess
from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, cast
from uuid import uuid4

RANKS = set("23456789TJQKA")
DEFAULT_OUTPUT_DIR = (
    Path.home() / "Library/Application Support/poker-ai/screenshot-states"
)


@dataclass
class Field:
    value: str | int | None
    source: str
    raw: str | None = None
    note: str | None = None


def observed(
    value: str | int | None,
    source: str = "image_ocr",
    *,
    raw: str | None = None,
    note: str | None = None,
) -> Field:
    return Field(value, source if value is not None else "unknown", raw, note)


@dataclass
class Seat:
    occupied: bool
    label: Field
    stack: Field
    hand_status: Field
    visible_cards: list[Field] = field(default_factory=list)
    x: float = 0.0
    y: float = 0.0


@dataclass
class TableState:
    game_type: Field
    street: Field
    board: list[Field]
    pot: Field
    small_blind: Field
    big_blind: Field
    ante: Field
    seats: list[Seat]
    dealer: Field
    action_status: Field
    unassociated_cards: list[Field] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Token:
    text: str
    x: float
    y: float
    w: float
    h: float

    @property
    def center(self) -> tuple[float, float]:
        return self.x + self.w / 2, self.y + self.h / 2


def distance(a: tuple[float, float], b: tuple[float, float]) -> float:
    return float(((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5)


def card_field(raw: Mapping[str, Any]) -> Field:
    reads = {str(item).strip().upper() for item in cast(list[object], raw["rankReads"])}
    exact = reads & RANKS
    rank: str | None = next(iter(exact)) if len(exact) == 1 else None
    rank_source = "image_ocr"
    if rank is None and "O" in reads and not exact:
        rank, rank_source = "Q", "inferred"
    color = raw.get("suitColor")
    ratio = raw.get("upperWidthRatio")
    darkened = bool(raw.get("darkened", False))
    suit: str | None = None
    if isinstance(ratio, (int, float)):
        if color == "red":
            if ratio < 0.55:
                suit = "d"
            elif ratio > 0.90 and not darkened:
                suit = "h"
        elif color == "black":
            if ratio > 0.68:
                suit = "c"
            elif ratio < 0.60 and not darkened:
                suit = "s"
    if rank is None and suit is None:
        return observed(None, note="rank and suit unreadable")
    value = f"{rank or '?'}{suit or '?'}"
    source = rank_source if rank_source == "inferred" else "image_ocr+shape"
    note = "confirm OCR normalization" if rank_source == "inferred" else None
    if suit is None:
        note = "suit unreadable; verify card"
    return observed(value, source, raw=",".join(sorted(reads)) or None, note=note)


def parse_observations(raw: Mapping[str, Any]) -> TableState:
    """Turn local OCR/shape observations into an editable, conservative state."""
    tokens = [Token(**item) for item in cast(list[dict[str, Any]], raw["tokens"])]
    cards = cast(list[dict[str, Any]], raw["cards"])
    headers = [t for t in tokens if "NLH" in t.text.upper()]
    header = min(headers, key=lambda t: t.y) if headers else None
    header_text = header.text if header is not None else ""
    blind_match = (
        re.search(
            r"NLH\s*[~\-]\s*(\d+)\s*/\s*(\d+)(?:\s*\(\s*A\s*:\s*(\d+)\s*\))?",
            header_text,
            re.IGNORECASE,
        )
        if header
        else None
    )
    small = (
        observed(int(blind_match[1]), raw=header_text)
        if blind_match
        else observed(None)
    )
    big = (
        observed(int(blind_match[2]), raw=header_text)
        if blind_match
        else observed(None)
    )
    ante = (
        observed(int(blind_match[3]), raw=header_text)
        if blind_match and blind_match[3]
        else observed(
            None, note="the next-blind notice does not establish the current ante"
        )
    )
    tournament = any("MULTI-TABLE TOURNAMENT" in t.text.upper() for t in tokens)
    game = (
        observed("NLH multi-table tournament", raw=header_text)
        if header and tournament
        else observed(None)
    )
    pot_candidates = [
        t
        for t in tokens
        if re.fullmatch(r"\d{1,6}", t.text) and 0.40 < t.x < 0.55 and 0.20 < t.y < 0.50
    ]
    pot_token = max(pot_candidates, key=lambda t: t.h) if pot_candidates else None
    pot = (
        observed(int(pot_token.text), raw=pot_token.text)
        if pot_token
        else observed(None)
    )
    board_candidates = sorted(
        (c for c in cards if c["region"] == "board"), key=lambda c: float(c["x"])
    )
    board = [card_field(c) for c in board_candidates[:5]]
    street_name = {0: "unknown", 3: "flop", 4: "turn", 5: "river"}.get(
        len(board), "unknown"
    )
    street = observed(
        street_name,
        "inferred" if street_name != "unknown" else "unknown",
        note="based on detected public-card count",
    )
    stack_tokens = [
        t for t in tokens if re.fullmatch(r"\d{2,6}", t.text) and t is not pot_token
    ]
    browser_chrome = any("/games/" in t.text.lower() for t in tokens)
    seats: list[Seat] = []
    used_names: set[tuple[float, float]] = set()
    for stack_token in stack_tokens:
        names = [
            t
            for t in tokens
            if t is not stack_token
            and re.search(r"[A-Za-z]", t.text)
            and (not browser_chrome or t.y > 0.15)
            and 0.0 < stack_token.y - t.y < 0.055
            and abs(stack_token.x - t.x) < 0.065
            and not re.search(
                r"POKER|NLH|BLIND|FOLD|TABLE|HIGH CARD|NOW|ANTE|NEXT|CHECK|POT",
                t.text,
                re.IGNORECASE,
            )
        ]
        if not names:
            continue
        name = min(names, key=lambda t: distance(t.center, stack_token.center))
        if (name.x, name.y) in used_names:
            continue
        used_names.add((name.x, name.y))
        seats.append(
            Seat(
                True,
                observed(name.text, raw=name.text),
                observed(int(stack_token.text), raw=stack_token.text),
                observed(None, note="occupied; in-hand status not established"),
                x=name.center[0],
                y=name.center[1],
            )
        )
    seats.sort(key=lambda seat: (seat.y, seat.x))
    for token in tokens:
        if token.text.strip().upper() != "FOLD" or not seats:
            continue
        target = min(seats, key=lambda seat: distance((seat.x, seat.y), token.center))
        if distance((target.x, target.y), token.center) < 0.13:
            target.hand_status = observed("folded", raw=token.text)
    unassociated: list[Field] = []
    for candidate in sorted(
        (c for c in cards if c["region"] == "visible_hole"), key=lambda c: float(c["x"])
    ):
        entry = card_field(candidate)
        center = (
            float(candidate["x"]) + float(candidate["w"]) / 2,
            float(candidate["y"]) + float(candidate["h"]) / 2,
        )
        ranked = sorted(seats, key=lambda seat: distance((seat.x, seat.y), center))
        if (
            not ranked
            or distance((ranked[0].x, ranked[0].y), center) > 0.16
            or (
                len(ranked) > 1
                and distance((ranked[1].x, ranked[1].y), center)
                < 1.10 * distance((ranked[0].x, ranked[0].y), center)
            )
        ):
            unassociated.append(entry)
        else:
            ranked[0].visible_cards.append(entry)
    markers = cast(list[dict[str, Any]], raw.get("dealerMarkers", []))
    dealer = observed(None, note="dealer marker not reliably recognized")
    if len(markers) == 1 and seats:
        point = (float(markers[0]["x"]), float(markers[0]["y"]))
        by_distance = sorted(
            enumerate(seats, 1),
            key=lambda pair: distance((pair[1].x, pair[1].y), point),
        )
        best = distance((by_distance[0][1].x, by_distance[0][1].y), point)
        next_best = (
            distance((by_distance[1][1].x, by_distance[1][1].y), point)
            if len(by_distance) > 1
            else 1.0
        )
        if best < 0.18 and next_best > 1.35 * best:
            dealer = Field(
                f"seat {by_distance[0][0]}",
                "image_shape",
                note="blue dealer marker nearest this seat; confirm",
            )
        else:
            dealer = Field(
                None,
                "image_shape",
                note="dealer marker visible, seat association uncertain",
            )
    return TableState(
        game,
        street,
        board,
        pot,
        small,
        big,
        ante,
        seats,
        dealer,
        observed(None, note="action controls do not establish whose turn it is"),
        unassociated,
        [
            "Occupied seats and confirmed in-hand players are distinct.",
            "No betting history, call amount or effective stack was inferred.",
        ],
    )


def known_cards(state: TableState) -> list[str]:
    values = [item.value for item in state.board]
    values += [item.value for seat in state.seats for item in seat.visible_cards]
    return [value for value in values if isinstance(value, str) and "?" not in value]


def validate_state(state: TableState) -> None:
    cards = [item.value for item in state.board]
    cards += [item.value for seat in state.seats for item in seat.visible_cards]
    for card in cards:
        if card is not None and (
            not isinstance(card, str)
            or not re.fullmatch(r"[2-9TJQKA][cdhs?]|\?[cdhs]", card)
        ):
            raise ValueError(f"invalid card: {card}")
    known = known_cards(state)
    if len(known) != len(set(known)):
        raise ValueError("duplicate visible card")
    expected = {"preflop": 0, "flop": 3, "turn": 4, "river": 5}
    if state.street.value not in (*expected, "unknown", None):
        raise ValueError("street must be preflop, flop, turn, river, or unknown")
    if (
        state.street.value in expected
        and len(state.board) != expected[state.street.value]
    ):
        raise ValueError("board length disagrees with street")
    if len(state.board) not in (0, 3, 4, 5):
        raise ValueError("board must contain 0, 3, 4, or 5 cards")
    for item in (
        state.pot,
        state.small_blind,
        state.big_blind,
        state.ante,
        *(seat.stack for seat in state.seats),
    ):
        if item.value is not None and (
            not isinstance(item.value, int) or item.value < 0
        ):
            raise ValueError("chip values must be nonnegative whole numbers")
    if any(len(seat.visible_cards) > 2 for seat in state.seats):
        raise ValueError("a seat cannot have more than two visible cards")


def summary(state: TableState, write: Callable[[str], None] = print) -> None:
    def show(item: Field) -> str:
        value = item.value if item.value is not None else "unknown"
        note = f" ({item.note})" if item.note else ""
        return f"{value} [{item.source}]{note}"

    write(f"Game: {show(state.game_type)} | Street: {show(state.street)}")
    write(f"Board: {' '.join(show(card) for card in state.board) or 'unknown'}")
    write(f"Pot: {show(state.pot)}")
    write(
        f"Blinds: {show(state.small_blind)}/{show(state.big_blind)}"
        f" | Ante: {show(state.ante)}"
    )
    write(f"Dealer: {show(state.dealer)} | Action status: {show(state.action_status)}")
    write("Seats (occupied does not imply still in hand):")
    for index, seat in enumerate(state.seats, 1):
        visible = (
            " ".join(show(card) for card in seat.visible_cards) or "none confirmed"
        )
        write(f"  {index}. {show(seat.label)} | stack {show(seat.stack)}")
        write(f"     hand {show(seat.hand_status)} | visible cards {visible}")
    if state.unassociated_cards:
        write(
            "Unassociated visible cards: "
            + " ".join(show(card) for card in state.unassociated_cards)
        )
    for note in state.notes:
        write(f"Note: {note}")


def apply_edit(state: TableState, path: str, text: str) -> None:
    if path == "board":
        state.board = (
            [Field(value, "user_correction") for value in text.split()]
            if text != "?"
            else []
        )
        return
    if path == "dealer":
        state.dealer = observed(None) if text == "?" else Field(text, "user_correction")
        return
    if path.startswith("seat."):
        parts = path.split(".")
        if (
            len(parts) != 3
            or not parts[1].isdigit()
            or not 1 <= int(parts[1]) <= len(state.seats)
        ):
            raise ValueError(
                "use seat.N.label, seat.N.stack, seat.N.status or seat.N.cards"
            )
        seat = state.seats[int(parts[1]) - 1]
        if parts[2] == "cards":
            seat.visible_cards = (
                []
                if text == "?"
                else [Field(value, "user_correction") for value in text.split()]
            )
            return
        item = {
            "label": seat.label,
            "stack": seat.stack,
            "status": seat.hand_status,
        }.get(parts[2])
        if item is None:
            raise ValueError("unknown seat field")
    else:
        item = {
            "game_type": state.game_type,
            "street": state.street,
            "pot": state.pot,
            "small_blind": state.small_blind,
            "big_blind": state.big_blind,
            "ante": state.ante,
            "action_status": state.action_status,
        }.get(path)
        if item is None:
            raise ValueError("unknown field")
    item.value = (
        None
        if text == "?"
        else int(text)
        if path.endswith(("pot", "blind", "ante", "stack"))
        else text
    )
    item.source = "user_correction"
    item.note = None


def save_json(payload: Mapping[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
        json.dump(payload, stream, indent=2)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())


def run_cli(
    argv: Sequence[str] | None = None,
    *,
    read: Callable[[str], str] = input,
    write: Callable[[str], None] = print,
) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "image", type=Path, help="one explicitly selected local screenshot"
    )
    parser.add_argument(
        "--user-folded",
        action="store_true",
        help="record your separate report that you already folded",
    )
    parser.add_argument(
        "--export", type=Path, help="write confirmed JSON to this new local path"
    )
    parser.add_argument(
        "--vision-binary",
        type=Path,
        default=Path(__file__).with_name("poker_now_vision"),
        help=argparse.SUPPRESS,
    )
    args = parser.parse_args(argv)
    if not args.image.is_file():
        parser.error("selected image does not exist")
    if not args.vision_binary.is_file():
        parser.error("local Vision helper is unavailable")
    try:
        result = subprocess.run(
            [str(args.vision_binary), str(args.image)],
            capture_output=True,
            text=True,
            check=True,
            timeout=90,
        )
        raw = cast(dict[str, Any], json.loads(result.stdout))
        state = parse_observations(raw)
    except (OSError, subprocess.SubprocessError, ValueError, KeyError) as error:
        parser.error(f"local image extraction failed: {error}")
    original = copy.deepcopy(state)
    write("Local screenshot observations (unknown is allowed; no move advice):")
    summary(state, write)
    while True:
        answer = read("Which numbered seat is yours? (? if unknown) > ").strip()
        if answer == "?":
            user_seat: int | None = None
            break
        if answer.isdigit() and 1 <= int(answer) <= len(state.seats):
            user_seat = int(answer)
            break
        write("Choose a listed seat number or ?.")
    folded_report: bool | None = True if args.user_folded else None
    if folded_report is None:
        while True:
            answer = read("Have you already folded? [y/n/?] > ").strip().lower()
            if answer in ("y", "yes", "n", "no", "?", ""):
                folded_report = (
                    answer in ("y", "yes") if answer not in ("?", "") else None
                )
                break
            write("Enter y, n, or ?.")
    if folded_report:
        state.action_status = Field(
            "No current action needed",
            "user_report",
            note="user reports already folded",
        )
        if user_seat is not None:
            state.seats[user_seat - 1].hand_status = Field("folded", "user_report")
        write("No current action needed (your report, independent of the image).")
    write("Edit a field by name, or type done. Use ? for unknown.")
    write(
        "Examples: board, pot, ante, dealer, seat.2.stack, seat.2.status, seat.2.cards"
    )
    corrections: list[dict[str, str]] = []
    while True:
        path = read("Field to edit [done] > ").strip()
        if path in ("", "done"):
            try:
                validate_state(state)
            except ValueError as error:
                write(f"State needs correction: {error}")
                continue
            summary(state, write)
            if read("Confirm this state? [y/n] > ").strip().lower() in ("y", "yes"):
                break
            continue
        text = read("Correct value (? for unknown) > ").strip()
        proposed = copy.deepcopy(state)
        try:
            apply_edit(proposed, path, text)
        except (ValueError, IndexError) as error:
            write(f"Correction rejected: {error}")
            continue
        state = proposed
        corrections.append({"field": path, "value": text})
    supplied = {
        "user_seat": user_seat,
        "already_folded": folded_report,
        "already_folded_source": "user_report"
        if folded_report is not None
        else "unknown",
    }
    payload = {
        "schema": 1,
        "observed": asdict(original),
        "user_supplied": supplied,
        "corrections": corrections,
        "confirmed": asdict(state),
    }
    destination: Path | None = args.export
    if destination is None and read(
        "Save confirmed JSON locally? [y/n] > "
    ).strip().lower() in ("y", "yes"):
        destination = (
            DEFAULT_OUTPUT_DIR
            / f"table-state-{datetime.now():%Y%m%d-%H%M%S}-{uuid4().hex}.json"
        )
    if destination is not None:
        try:
            save_json(payload, destination)
        except OSError as error:
            parser.error(f"JSON export failed: {error}")
        write(f"Saved confirmed state to {destination}")


if __name__ == "__main__":
    try:
        run_cli()
    except (EOFError, KeyboardInterrupt):
        print("\nImport cancelled; no state saved.")
