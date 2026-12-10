"""Independent small-ledger checks for the offline river call decision."""

import json
import math
import subprocess
import sys
from pathlib import Path

import pytest

from poker_ai.cards import parse_card
from poker_ai.evaluator import evaluate_best_reference

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

from poker_river_call import (  # noqa: E402
    RiverCallResult,
    WeightedCombo,
    analyze_river_call,
    load_range_file,
    parse_range_text,
)

HERO = (parse_card("As"), parse_card("Ad"))
BOARD = tuple(parse_card(card) for card in ("2c", "3d", "4h", "5s", "9c"))
TURN_BOARD = BOARD[:4]


def run(range_text: str, pot: float = 60, call: float = 20) -> RiverCallResult:
    return analyze_river_call(HERO, BOARD, pot, call, parse_range_text(range_text))


def test_certain_win_and_loss_use_incremental_ledger() -> None:
    winner = run("QcQd:1")
    loser = run("6c7d:1")
    assert (
        winner.win_probability,
        winner.tie_probability,
        winner.loss_probability,
    ) == (1, 0, 0)
    assert winner.call_ev_chips == 60  # receives old pot after recovering call
    assert (loser.win_probability, loser.call_ev_chips) == (0, -20)
    assert winner.fold_ev_chips == loser.fold_ev_chips == 0


def test_board_forced_tie_splits_both_players_contributions() -> None:
    board = tuple(parse_card(card) for card in ("As", "Ks", "Qh", "Jd", "Tc"))
    hero = (parse_card("2c"), parse_card("3d"))
    result = analyze_river_call(hero, board, 60, 20, parse_range_text("4c5d:1"))
    assert (
        result.win_probability,
        result.tie_probability,
        result.loss_probability,
    ) == (0, 1, 0)
    assert result.equity == 0.5
    assert result.call_ev_chips == 20  # independent tie ledger: (P-C)/2


def test_weighted_win_tie_loss_and_independent_payoff_ledger() -> None:
    result = run("QcQd:2,AhKd:1,6c7d:1")
    assert (result.street, result.legal_worlds) == ("river", 3)
    assert (
        result.win_probability,
        result.tie_probability,
        result.loss_probability,
    ) == (0.5, 0.25, 0.25)
    assert math.isclose(
        result.win_probability + result.tie_probability + result.loss_probability, 1
    )
    assert result.equity == 0.625
    # Two wins at +60, one tie at +(60-20)/2, one loss at -20.
    assert result.call_ev_chips == (2 * 60 + (60 - 20) / 2 - 20) / 4 == 30
    assert result.break_even_equity == 0.25
    assert result.decision == "call"


def test_break_even_and_tolerance() -> None:
    equal = run("QcQd:1,6c7d:1", 20, 20)
    assert equal.equity == equal.break_even_equity == 0.5
    assert equal.call_ev_chips == 0
    assert equal.decision == "indifferent within tolerance"
    close = run("QcQd:1.00000000001,6c7d:1", 20, 20)
    assert 0 < close.call_ev_chips < 1e-9
    assert close.decision == "indifferent within tolerance"
    assert run("QcQd:1,6c7d:2", 20, 20).decision == "fold"


def test_blocked_mass_and_normalized_legal_range() -> None:
    result = run("AsKh:3,QcQd:2,6c7d:1")
    assert (
        result.input_combinations,
        result.legal_combinations,
        result.blocked_combinations,
    ) == (3, 2, 1)
    assert (result.input_mass, result.legal_mass, result.blocked_mass) == (6, 3, 3)
    assert result.surviving_mass_fraction == 0.5
    assert result.blocked_hands == ("KhAs",)
    assert result.win_probability == pytest.approx(2 / 3)
    assert result.loss_probability == pytest.approx(1 / 3)


@pytest.mark.parametrize(
    "range_text",
    [
        "QcQd:-1",
        "QcQd:nan",
        "QcQd:inf",
        "QcQd:bad",
        "QcQc:1",
        "QcQd:1,QdQc:2",
        "",
        "Ac:1",
    ],
)
def test_malformed_range_rejected(range_text: str) -> None:
    with pytest.raises((ValueError, TypeError)):
        parse_range_text(range_text)


@pytest.mark.parametrize("range_text", ["AsKh:1", "QcQd:0,AsKh:1"])
def test_no_positive_legal_mass_rejected(range_text: str) -> None:
    with pytest.raises(ValueError, match="no positive legal"):
        run(range_text)


@pytest.mark.parametrize(
    "pot,call",
    [(0, 1), (1, 0), (-1, 1), (10, 11), (float("inf"), 1), (10, float("nan"))],
)
def test_invalid_accounting_rejected(pot: float, call: float) -> None:
    with pytest.raises(ValueError):
        run("QcQd:1", pot, call)


def test_duplicate_known_cards_and_direct_duplicate_combos_rejected() -> None:
    with pytest.raises(ValueError, match="duplicate card"):
        analyze_river_call(
            HERO, (HERO[0],) + BOARD[1:], 60, 20, parse_range_text("QcQd:1")
        )
    combo = WeightedCombo((parse_card("Qc"), parse_card("Qd")), 1)
    with pytest.raises(ValueError, match="duplicate physical"):
        analyze_river_call(HERO, BOARD, 60, 20, (combo, combo))


def test_existing_physical_combo_file_shape(tmp_path: Path) -> None:
    path = tmp_path / "range.json"
    path.write_text(json.dumps({"hands": [{"cards": ["Qc", "Qd"], "weight": 2}]}))
    assert load_range_file(path) == parse_range_text("QcQd:2")
    path.write_text(json.dumps({"hands": [{"cards": ["Qc", "Qd"], "weight": True}]}))
    with pytest.raises(ValueError, match="weight"):
        load_range_file(path)


def test_documented_command_and_required_accounting_assertion() -> None:
    script = Path(__file__).resolve().parents[1] / "scripts/poker_river_call.py"
    command = [
        sys.executable,
        str(script),
        "--hero",
        "As",
        "Ad",
        "--board",
        "2c",
        "3d",
        "4h",
        "5s",
        "9c",
        "--pot",
        "60",
        "--call",
        "20",
        "--range",
        "QcQd:2,AhKd:1,6c7d:1",
    ]
    without_assertion = subprocess.run(command, capture_output=True, text=True)
    assert without_assertion.returncode != 0
    assert "--single-pot-chip-ev" in without_assertion.stderr
    result = subprocess.run(
        [*command, "--single-pot-chip-ev"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert "Win 50.000000%  Tie 25.000000%  Loss 25.000000%" in result.stdout
    assert "call - fold +30.000000" in result.stdout


def test_turn_certain_win_loss_and_board_forced_tie() -> None:
    royal_board = tuple(parse_card(card) for card in ("Th", "Jh", "Qh", "Kh"))
    winner = analyze_river_call(
        (parse_card("Ah"), parse_card("2c")),
        royal_board,
        60,
        20,
        parse_range_text("4c5d:1"),
    )
    loser = analyze_river_call(
        (parse_card("2c"), parse_card("3d")),
        royal_board,
        60,
        20,
        parse_range_text("Ah4c:1"),
    )
    assert (winner.street, winner.legal_worlds) == ("turn", 44)
    assert (winner.win_probability, winner.call_ev_chips) == (1, 60)
    assert (loser.loss_probability, loser.call_ev_chips) == (1, -20)
    board = tuple(parse_card(card) for card in ("As", "Ah", "Ad", "Ac"))
    tied = analyze_river_call(
        (parse_card("2c"), parse_card("3d")),
        board,
        60,
        20,
        parse_range_text("2h3s:1"),
    )
    assert (tied.tie_probability, tied.equity, tied.call_ev_chips) == (1, 0.5, 20)
    assert tied.legal_worlds == 44


def test_turn_weighted_outcomes_and_blocked_range_mass() -> None:
    result = analyze_river_call(
        HERO,
        TURN_BOARD,
        60,
        20,
        parse_range_text("QcQd:2,AhKd:1,6c7d:1,AsKh:3"),
    )
    assert (result.street, result.legal_worlds) == ("turn", 3 * 44)
    assert (result.input_mass, result.blocked_mass, result.legal_mass) == (7, 3, 4)
    assert result.blocked_hands == ("KhAs",)
    # QcQd: 38 wins, six board-straight ties (four sixes, two aces); AhKd: 44 ties;
    # 6c7d: 44 losses. Hand weights are 2:1:1, each over 44 rivers.
    assert result.win_probability == pytest.approx(19 / 44)
    assert result.tie_probability == pytest.approx(14 / 44)
    assert result.loss_probability == pytest.approx(1 / 4)
    assert result.equity == pytest.approx(13 / 22)
    assert result.call_ev_chips == pytest.approx((13 / 22) * 80 - 20)


def test_turn_independent_five_card_reference_enumeration() -> None:
    combos = parse_range_text("QcQd:2,AhKd:1,6c7d:1,AsKh:3")
    result = analyze_river_call(HERO, TURN_BOARD, 60, 20, combos)
    known = set(HERO + TURN_BOARD)
    reference = [0.0, 0.0, 0.0]
    legal_mass = 4.0  # independently count the three unblocked weighted hands
    counted = 0
    for combo in combos:
        if known.intersection(combo.cards):
            continue
        available = [
            card for card in range(52) if card not in known and card not in combo.cards
        ]
        assert len(available) == 44
        for river in available:
            final_board = TURN_BOARD + (river,)
            hero_rank = evaluate_best_reference(HERO + final_board)
            other_rank = evaluate_best_reference(combo.cards + final_board)
            slot = 0 if hero_rank > other_rank else 1 if hero_rank == other_rank else 2
            reference[slot] += combo.weight / (legal_mass * 44)
            counted += 1
    assert counted == result.legal_worlds == 132
    assert (
        result.win_probability,
        result.tie_probability,
        result.loss_probability,
    ) == pytest.approx(reference)
    # Direct terminal payout ledger, independent of the equity formula.
    assert result.call_ev_chips == pytest.approx(
        reference[0] * 60 + reference[1] * (60 - 20) / 2 - reference[2] * 20
    )


def test_turn_break_even_and_existing_tolerance() -> None:
    board = tuple(parse_card(card) for card in ("As", "Ah", "Ad", "Ac"))
    hero = (parse_card("Js"), parse_card("Jd"))
    equal = analyze_river_call(hero, board, 20, 20, parse_range_text("TsTd:19,QsQd:17"))
    assert equal.equity == equal.break_even_equity == 0.5
    assert equal.decision == "indifferent within tolerance"
    close = analyze_river_call(
        hero, board, 20, 20, parse_range_text("TsTd:19.00000000001,QsQd:17")
    )
    assert 0 < close.call_ev_chips < 1e-9
    assert close.decision == "indifferent within tolerance"


@pytest.mark.parametrize(
    "board",
    [("2c", "3d", "4h"), ("2c", "3d", "4h", "5s", "9c", "Tc")],
)
def test_turn_and_river_only(board: tuple[str, ...]) -> None:
    with pytest.raises(ValueError, match="four- or five-card"):
        analyze_river_call(
            HERO,
            tuple(parse_card(card) for card in board),
            60,
            20,
            parse_range_text("QcQd:1"),
        )


def test_turn_rejects_duplicate_known_card() -> None:
    with pytest.raises(ValueError, match="duplicate card"):
        analyze_river_call(
            HERO,
            (HERO[0],) + TURN_BOARD[1:],
            60,
            20,
            parse_range_text("QcQd:1"),
        )


def test_documented_turn_command() -> None:
    script = Path(__file__).resolve().parents[1] / "scripts/poker_river_call.py"
    command = [
        sys.executable,
        str(script),
        "--hero",
        "As",
        "Ad",
        "--board",
        "2c",
        "3d",
        "4h",
        "5s",
        "--pot",
        "60",
        "--call",
        "20",
        "--range",
        "QcQd:2,AhKd:1,6c7d:1,AsKh:3",
        "--single-pot-chip-ev",
    ]
    result = subprocess.run(command, capture_output=True, text=True, check=True)
    assert "Street: turn; legal opponent-hand/river worlds: 132" in result.stdout
    assert "Blocked hands: KhAs" in result.stdout
    assert "Decision under supplied range: call" in result.stdout
