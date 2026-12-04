"""Prospective source, inventory, and resource guards without real outcomes."""

import json
import sys
from pathlib import Path
from typing import Any

import pytest
from numpy.random import PCG64, Generator

from poker_ai.cards import parse_card

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from dcfr_high_spr_80m_new_physical.selection import (  # noqa: E402
    draw_candidate,
    forbidden_signatures,
    save,
)
from high_spr_cubic_average_transfer.forecast import own_forecast  # noqa: E402
from high_spr_cubic_average_transfer.gate import (  # noqa: E402
    require_selection,
    source_fingerprint,
)
from high_spr_cubic_average_transfer.plan import (  # noqa: E402
    GAMES,
    contract,
    paths,
)
from river_generalization.selection import rank_signature  # noqa: E402


def test_published_contract_excludes_every_prior_physical_input() -> None:
    data = contract(ROOT)
    assert len(data["excluded_input_sha256"]) == 103
    forbidden = forbidden_signatures(ROOT, data)
    for directory in (
        "configs/dcfr-high-spr-physical-transfer-spots",
        "configs/dcfr-high-spr-80m-new-physical-spots",
    ):
        for path in (ROOT / directory).glob("*.json"):
            board = json.loads(path.read_bytes())["board"]
            assert rank_signature([parse_card(card) for card in board]) in forbidden
    assert len(paths()) == 8


def test_proof_is_blocked_before_source_and_cohort_publication(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from high_spr_cubic_average_transfer import gate

    def absent(*_args: object) -> None:
        raise FileNotFoundError("source receipt absent")

    monkeypatch.setattr(gate, "require_archive", absent)
    with pytest.raises(FileNotFoundError, match="source receipt absent"):
        require_selection(ROOT, source_fingerprint(ROOT))


def test_private_draw_keeps_pinned_public_template() -> None:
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


def test_selection_record_refuses_overwrite(tmp_path: Path) -> None:
    path = tmp_path / "result.json"
    save(path, {"status": "first"})
    with pytest.raises(FileExistsError):
        save(path, {"status": "replacement"})
    assert json.loads(path.read_text()) == {"status": "first"}


def test_profile_rejects_incomplete_repeat() -> None:
    with pytest.raises(ArithmeticError, match="complete capped"):
        own_forecast({"status": "failed_retained", "seconds": 10.0})
