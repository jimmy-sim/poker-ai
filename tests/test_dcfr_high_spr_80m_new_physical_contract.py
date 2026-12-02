"""Synthetic guards for the prospectively fixed four-input comparison."""

import json
import sys
from pathlib import Path
from typing import Any

import pytest
from numpy.random import PCG64, Generator

from poker_ai.cards import parse_card
from poker_ai.postflop.river_study import Deadline

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from dcfr_high_spr_80m_new_physical.forecast import own_forecast  # noqa: E402
from dcfr_high_spr_80m_new_physical.gate import (  # noqa: E402
    require_selection,
    source_fingerprint,
)
from dcfr_high_spr_80m_new_physical.plan import (  # noqa: E402
    CANDIDATE,
    CONTROL,
    GAMES,
    LABELS,
    contract,
    paths,
)
from dcfr_high_spr_80m_new_physical.report import (  # noqa: E402
    candidate_budget_response,
    decision,
)
from dcfr_high_spr_80m_new_physical.selection import (  # noqa: E402
    draw_candidate,
    first_acceptable_board,
    forbidden_signatures,
    save,
)
from river_generalization.selection import rank_signature  # noqa: E402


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
    assert len(data["excluded_input_sha256"]) == 99
    forbidden = forbidden_signatures(ROOT, data)
    for path in (ROOT / "configs/dcfr-high-spr-physical-transfer-spots").glob("*.json"):
        board = json.loads(path.read_bytes())["board"]
        assert rank_signature([parse_card(card) for card in board]) in forbidden
    assert len(paths()) == 8


def test_proof_is_blocked_before_source_publication(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from dcfr_high_spr_80m_new_physical import gate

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


def test_fixed_candidate_budget_response_keeps_every_case() -> None:
    cases = [
        dict(
            game=game,
            arm=CANDIDATE,
            seed=0,
            work_label=work,
            readout="average",
            exploitability_fraction_initial_pot=(0.004 if work == LABELS[0] else 0.003),
        )
        for game in GAMES
        for work in LABELS
    ]
    response = candidate_budget_response(cases)
    assert [row["game"] for row in response] == list(GAMES)
    assert all(
        row["candidate_80m_minus_40m"] == pytest.approx(-0.001) for row in response
    )
    with pytest.raises(ArithmeticError, match="one candidate average"):
        candidate_budget_response(cases[:-1])


def test_profile_rejects_incomplete_repeat() -> None:
    with pytest.raises(ArithmeticError, match="complete capped"):
        own_forecast({"status": "failed_retained", "seconds": 10.0})


def test_80m_profile_forecast_uses_all_24_fixed_paths() -> None:
    specs = paths()

    def record(path_seconds: float) -> dict[str, Any]:
        workers = []
        for slot in (0, 1):
            summaries = [
                dict(
                    index=index,
                    repeat=index // len(specs),
                    path=dict(
                        index=specs[index % len(specs)].index,
                        game=specs[index % len(specs)].game,
                        arm=specs[index % len(specs)].arm,
                        seed=0,
                    ),
                    captures=2,
                    final_work=5_000_000,
                    whole_path_seconds=path_seconds,
                    worker_peak_rss_bytes=500_000_000,
                )
                for index in range(slot, 24, 2)
            ]
            workers.append(
                dict(
                    exitcode=0,
                    messages=[dict(kind="done", summary=dict(summaries=summaries))],
                )
            )
        return dict(
            status="completed",
            worker_count=2,
            assignments=[list(range(0, 24, 2)), list(range(1, 24, 2))],
            seconds=800.0,
            workers=workers,
        )

    admitted = own_forecast(record(10.0))
    assert admitted["status"] == "admitted"
    assert admitted["T_seconds"] == pytest.approx(640.0)
    assert admitted["strict_bound_seconds"] == pytest.approx(2480.0)
    rejected = own_forecast(record(100.0))
    assert rejected["status"] == "rejected"
    assert rejected["strict_bound_seconds"] == pytest.approx(14_000.0)
