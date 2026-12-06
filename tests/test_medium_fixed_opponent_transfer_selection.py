"""Score-free first-eligible selection and immutable issue #170 contract tests."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from numpy.random import PCG64, Generator

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from medium_fixed_opponent_transfer.plan import contract  # noqa: E402
from medium_fixed_opponent_transfer.selection import (  # noqa: E402
    candidate,
    first_board,
    forbidden_signatures,
)
from river_generalization.selection import rank_signature  # noqa: E402

from poker_ai.cards import parse_card  # noqa: E402
from poker_ai.postflop.river_study import Deadline  # noqa: E402


def test_published_contract_and_103_exclusions() -> None:
    inventory = contract(ROOT)
    assert len(inventory["entries"]) == 103
    assert len(forbidden_signatures(inventory)) > 0


def test_first_eligible_skips_forbidden_and_logs_every_draw(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        "medium_fixed_opponent_transfer.selection.texture_matches",
        lambda _board, _texture: True,
    )
    seed = 381
    expected_rng = Generator(PCG64(seed))
    first = [int(card) for card in expected_rng.choice(52, 4, replace=False)]
    second = [int(card) for card in expected_rng.choice(52, 4, replace=False)]
    assert len({card // 4 for card in first}) == 4
    assert len({card // 4 for card in second}) == 4
    forbidden = {rank_signature(first)}
    events = tmp_path / "events.jsonl"
    board, draws = first_board(
        Generator(PCG64(seed)), forbidden, "dry", "dry_a", events, Deadline(5)
    )
    assert draws == 2 and board == second
    assert rank_signature(second) in forbidden
    log = [json.loads(line) for line in events.read_text().splitlines()]
    assert [line["reason"] for line in log] == ["excluded_signature", "selected"]
    assert all(line["kind"] == "board_draw" for line in log)


def test_candidate_copies_public_context_and_draws_disjoint_ranges() -> None:
    board = [parse_card(card) for card in ("3c", "7d", "Jh", "Ks")]
    row = candidate(ROOT, "medium_dry_oop_a", board, Generator(PCG64(9)))
    template = json.loads(
        (
            ROOT
            / "configs/known-turn-collision-medium-transfer-spots"
            / "collision_medium_dry_oop_a.json"
        ).read_text()
    )
    assert {
        key: value
        for key, value in row.items()
        if key not in {"name", "board", "ranges", "max_tree_nodes"}
    } == {
        key: value
        for key, value in template.items()
        if key not in {"name", "board", "ranges", "max_tree_nodes"}
    }
    cards = [
        parse_card(card)
        for seat in row["ranges"]
        for combo in seat
        for card in combo["cards"]
    ]
    assert len(cards) == len(set(cards)) == 20
    assert not set(cards).intersection(board)
    assert all(1 <= combo["weight"] <= 3 for seat in row["ranges"] for combo in seat)


def test_candidate_rejects_changed_template(tmp_path: Path) -> None:
    with pytest.raises((FileNotFoundError, ArithmeticError)):
        candidate(tmp_path, "medium_dry_oop_a", [0, 4, 8, 12], Generator(PCG64(0)))
