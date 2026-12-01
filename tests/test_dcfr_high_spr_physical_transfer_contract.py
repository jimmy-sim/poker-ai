"""Synthetic guards for the prospectively fixed four-input comparison."""

import json
from pathlib import Path
from typing import Any

import pytest
from dcfr_high_spr_physical_transfer.forecast import own_forecast
from dcfr_high_spr_physical_transfer.gate import (
    require_selection,
    source_fingerprint,
)
from dcfr_high_spr_physical_transfer.plan import (
    CANDIDATE,
    CONTROL,
    GAMES,
    LABELS,
    contract,
    paths,
)
from dcfr_high_spr_physical_transfer.report import decision
from dcfr_high_spr_physical_transfer.selection import (
    draw_candidate,
    first_acceptable_board,
    forbidden_signatures,
    save,
)
from numpy.random import PCG64, Generator

from poker_ai.cards import parse_card
from poker_ai.postflop.river_study import Deadline

ROOT = Path(__file__).resolve().parents[1]


def _cases(
    differences: tuple[float, ...], *, coverage: float = 1.0
) -> list[dict[str, Any]]:
    rows = []
    for game, difference in zip(GAMES, differences, strict=True):
        for arm, score in ((CONTROL, 0.005), (CANDIDATE, 0.005 + difference)):
            rows.append(
                dict(
                    game=game,
                    arm=arm,
                    seed=0,
                    work_label=LABELS[-1],
                    readout="average" if arm == CANDIDATE else "linear_average",
                    exploitability_fraction_initial_pot=score,
                    whole_coverage=coverage,
                    recall_violations=0,
                )
            )
    return rows


def test_published_contract_and_complete_exclusion_inventory() -> None:
    data = contract(ROOT)
    assert len(data["excluded_input_sha256"]) == 95
    assert len(forbidden_signatures(ROOT, data)) > 0
    assert len(paths()) == 8


def test_proof_is_blocked_before_source_publication(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from dcfr_high_spr_physical_transfer import gate

    def absent(*_args: object) -> None:
        raise FileNotFoundError("source receipt absent")

    monkeypatch.setattr(gate, "require_archive", absent)
    with pytest.raises(FileNotFoundError, match="source receipt absent"):
        require_selection(ROOT, source_fingerprint(ROOT))


def test_private_draw_preserves_known_public_template() -> None:
    data = contract(ROOT)
    template: dict[str, Any] = json.loads(
        (ROOT / "configs/spots/dry_high_oop.json").read_bytes()
    )
    board = [parse_card(card) for card in template["board"]]
    candidate = draw_candidate(ROOT, GAMES[0], board, Generator(PCG64(42)), data)
    assert candidate["board"] == template["board"]
    assert candidate["pot"] == template["pot"] == 4
    assert candidate["stacks"] == template["stacks"] == [198, 198]
    assert candidate["actor"] == template["actor"]
    assert candidate["action_abstraction"] == template["action_abstraction"]
    cards = [
        parse_card(card)
        for seat in candidate["ranges"]
        for combo in seat
        for card in combo["cards"]
    ]
    assert len(cards) == len(set(cards)) == 8
    assert not set(cards).intersection(board)
    assert all(
        1 <= combo["weight"] <= 3 for seat in candidate["ranges"] for combo in seat
    )


def test_first_draw_is_logged_and_never_replaced(tmp_path: Path) -> None:
    events = tmp_path / "draws.jsonl"
    forbidden: set[tuple[tuple[int, ...], int]] = set()
    board, signature, draws = first_acceptable_board(
        Generator(PCG64(42)),
        forbidden,
        "dry",
        "test_dry",
        10_000,
        events,
        Deadline(60),
    )
    records = [json.loads(line) for line in events.read_text().splitlines()]
    assert len(records) == draws
    assert [row["draw"] for row in records] == list(range(1, draws + 1))
    assert records[-1]["reason"] == "selected"
    assert all(row["reason"] != "selected" for row in records[:-1])
    assert [parse_card(card) for card in records[-1]["board"]] == board
    assert signature in forbidden
    with pytest.raises(ArithmeticError, match="draw cap exhausted"):
        first_acceptable_board(
            Generator(PCG64(42)),
            forbidden,
            "dry",
            "test_dry",
            0,
            tmp_path / "other.jsonl",
            Deadline(60),
        )


def test_selection_record_refuses_overwrite(tmp_path: Path) -> None:
    path = tmp_path / "result.json"
    save(path, {"status": "first"})
    with pytest.raises(FileExistsError):
        save(path, {"status": "replacement"})
    assert json.loads(path.read_text()) == {"status": "first"}


def test_four_input_strength_rule_and_boundaries() -> None:
    assert (
        decision(_cases((-0.001, -0.001, -0.001, 0.001)))["classification"]
        == "positive"
    )
    assert (
        decision(_cases((-0.001, 0.0, -0.001, 0.0)))["classification"] == "inconclusive"
    )
    assert (
        decision(_cases((-0.001, -0.001, -0.001, 0.001001)))["classification"]
        == "negative"
    )
    assert (
        decision(_cases((-0.001, -0.001, -0.001, 0.001), coverage=0.94))[
            "classification"
        ]
        == "negative"
    )


def test_four_input_rule_rejects_missing_pair() -> None:
    with pytest.raises(ArithmeticError, match="eight fixed final"):
        decision(_cases((-0.001,) * 4)[:-1])


def test_profile_rejects_incomplete_repeat() -> None:
    with pytest.raises(ArithmeticError, match="complete capped"):
        own_forecast({"status": "failed_retained", "seconds": 10.0})
