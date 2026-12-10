"""Independent small-ledger checks for the offline river call decision."""

import json
import math
import subprocess
import sys
from pathlib import Path

import pytest

from poker_ai.cards import parse_card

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
