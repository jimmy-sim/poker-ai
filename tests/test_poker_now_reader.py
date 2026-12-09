"""Private-safe synthetic observations for the manual screenshot reader."""

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import poker_now_reader as reader  # noqa: E402


def token(text: str, x: float, y: float) -> dict[str, object]:
    return {"text": text, "x": x, "y": y, "w": 0.04, "h": 0.025}


def card(
    rank: str, color: str, ratio: float, x: float, region: str = "board"
) -> dict[str, object]:
    return {
        "region": region,
        "x": x,
        "y": 0.38 if region == "board" else 0.71,
        "w": 0.08,
        "h": 0.15,
        "rankReads": [rank],
        "suitColor": color,
        "upperWidthRatio": ratio,
        "darkened": False,
    }


def synthetic() -> dict[str, object]:
    """An invented board/range of labels, distinct from both supplied images."""
    return {
        "tokens": [
            token("MULTI-TABLE TOURNAMENT", 0.78, 0.07),
            token("NLH ~ 2 / 4 (A: 1)", 0.78, 0.10),
            token("50", 0.48, 0.29),
            token("North", 0.20, 0.25),
            token("100", 0.20, 0.28),
            token("South", 0.63, 0.74),
            token("90", 0.63, 0.77),
            token("FOLD", 0.18, 0.32),
        ],
        "cards": [
            card("T", "black", 0.52, 0.28),
            card("7", "black", 0.83, 0.37),
            card("2", "red", 1.18, 0.46),
            card("9", "red", 0.32, 0.54, "visible_hole"),
            card("K", "black", 0.82, 0.59, "visible_hole"),
        ],
        "dealerMarkers": [{"x": 0.65, "y": 0.68, "area": 50}],
    }


def test_synthetic_variation_extracts_table_and_separates_occupied_from_folded() -> (
    None
):
    state = reader.parse_observations(synthetic())
    reader.validate_state(state)
    assert [value.value for value in state.board] == ["Ts", "7c", "2h"]
    assert state.street.value == "flop" and state.street.source == "inferred"
    assert (
        state.pot.value,
        state.small_blind.value,
        state.big_blind.value,
        state.ante.value,
    ) == (50, 2, 4, 1)
    assert len(state.seats) == 2 and all(seat.occupied for seat in state.seats)
    assert state.seats[0].hand_status.value == "folded"
    assert state.seats[1].hand_status.value is None
    assert [value.value for value in state.seats[1].visible_cards] == ["9d", "Kc"]
    assert state.action_status.value is None


def test_unknowns_and_next_blind_ante_not_promoted() -> None:
    raw = {
        "tokens": [
            token("NLH ~ 5 / 10", 0.8, 0.1),
            token("NEXT BLIND 5/10 (A: 1)", 0.8, 0.15),
        ],
        "cards": [],
        "dealerMarkers": [],
    }
    state = reader.parse_observations(raw)
    reader.validate_state(state)
    assert state.ante.value is None and state.street.value == "unknown"
    assert state.pot.value is None and not state.seats


def test_ambiguous_or_darkened_cards_stay_unknown() -> None:
    dark = card("J", "black", 0.49, 0.57, "visible_hole")
    dark["darkened"] = True
    assert reader.card_field(dark).value == "J?"
    dark_red = card("4", "red", 0.95, 0.57, "visible_hole")
    dark_red["darkened"] = True
    assert reader.card_field(dark_red).value == "4?"
    unreadable = card("", "red", 0.70, 0.3)
    assert reader.card_field(unreadable).value is None
    normalized = card("o", "black", 0.84, 0.3)
    result = reader.card_field(normalized)
    assert result.value == "Qc" and result.source == "inferred"


@pytest.mark.parametrize(
    "change,match",
    [
        ("duplicate", "duplicate visible card"),
        ("negative", "nonnegative"),
        ("street", "board length"),
        ("invalid", "invalid card"),
    ],
)
def test_validation_rejects_invalid_state(change: str, match: str) -> None:
    state = reader.parse_observations(synthetic())
    if change == "duplicate":
        state.board[1].value = "Ts"
    elif change == "negative":
        state.pot.value = -1
    elif change == "street":
        state.street.value = "river"
    else:
        state.board[0].value = "10h"
    with pytest.raises(ValueError, match=match):
        reader.validate_state(state)


def test_edit_and_export_keep_observations_context_and_corrections_separate(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    image = tmp_path / "example.png"
    binary = tmp_path / "local-helper"
    image.write_bytes(b"synthetic fixture path")
    binary.write_bytes(b"helper path")
    output = tmp_path / "confirmed.json"

    def fake_run(*args: object, **kwargs: object) -> object:
        return type("Result", (), {"stdout": json.dumps(synthetic())})()

    monkeypatch.setattr(subprocess, "run", fake_run)
    answers = iter(("1", "board", "Tc 7c 2h", "done", "y"))
    messages: list[str] = []
    reader.run_cli(
        [
            str(image),
            "--user-folded",
            "--export",
            str(output),
            "--vision-binary",
            str(binary),
        ],
        read=lambda _: next(answers),
        write=messages.append,
    )
    saved = json.loads(output.read_text())
    assert saved["observed"]["board"][0]["value"] == "Ts"
    assert saved["confirmed"]["board"][0]["value"] == "Tc"
    assert saved["confirmed"]["action_status"]["value"] == "No current action needed"
    assert saved["user_supplied"]["user_seat"] == 1
    assert saved["user_supplied"]["already_folded"] is True
    assert saved["corrections"] == [{"field": "board", "value": "Tc 7c 2h"}]
    assert output.stat().st_mode & 0o777 == 0o600
    assert any("No current action needed" in line for line in messages)


def test_unknown_user_and_controls_do_not_create_turn_claim(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    image = tmp_path / "example.png"
    binary = tmp_path / "helper"
    image.write_bytes(b"image")
    binary.write_bytes(b"helper")
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *a, **kw: type("Result", (), {"stdout": json.dumps(synthetic())})(),
    )
    answers = iter(("?", "?", "done", "y", "n"))
    messages: list[str] = []
    reader.run_cli(
        [str(image), "--vision-binary", str(binary)],
        read=lambda _: next(answers),
        write=messages.append,
    )
    assert any("Action status: unknown [unknown]" in line for line in messages)


def test_export_never_overwrites_existing_file(tmp_path: Path) -> None:
    target = tmp_path / "confirmed.json"
    target.write_text("original")
    with pytest.raises(FileExistsError):
        reader.save_json({"state": "new"}, target)
    assert target.read_text() == "original"


def test_correction_can_change_street_and_board_together() -> None:
    state = reader.parse_observations(synthetic())
    reader.apply_edit(state, "board", "Tc 7c 2h As")
    reader.apply_edit(state, "street", "turn")
    reader.validate_state(state)
    assert state.board[-1].value == "As"
    assert state.street.source == "user_correction"


def test_observation_copy_is_independent() -> None:
    observed_state = reader.parse_observations(synthetic())
    confirmed = copy.deepcopy(observed_state)
    reader.apply_edit(confirmed, "pot", "70")
    assert observed_state.pot.value == 50
    assert confirmed.pot.value == 70


def test_conflicting_observation_can_be_corrected_before_confirmation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    image = tmp_path / "example.png"
    binary = tmp_path / "helper"
    image.write_bytes(b"image")
    binary.write_bytes(b"helper")
    raw = synthetic()
    raw["cards"][1]["rankReads"] = ["T"]  # type: ignore[index]
    raw["cards"][1]["suitColor"] = "black"  # type: ignore[index]
    raw["cards"][1]["upperWidthRatio"] = 0.52  # type: ignore[index]
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *a, **kw: type("Result", (), {"stdout": json.dumps(raw)})(),
    )
    answers = iter(("?", "?", "done", "board", "Ts 7c 2h", "done", "y", "n"))
    messages: list[str] = []
    reader.run_cli(
        [str(image), "--vision-binary", str(binary)],
        read=lambda _: next(answers),
        write=messages.append,
    )
    assert any("duplicate visible card" in line for line in messages)
