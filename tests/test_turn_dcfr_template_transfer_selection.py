"""The new-input selector cannot reuse inspected cards or favor collisions."""

import json
import sys
from pathlib import Path

import pytest
from numpy.random import PCG64, Generator

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import turn_dcfr_template_transfer.gate as gate  # noqa: E402
from river_generalization.selection import rank_signature  # noqa: E402
from turn_collision_transfer_selection import candidate  # noqa: E402
from turn_dcfr_template_transfer import selection as selector  # noqa: E402
from turn_dcfr_template_transfer.gate import SCREEN  # noqa: E402
from turn_dcfr_template_transfer.plan import (  # noqa: E402
    CANDIDATE,
    CONTROL,
    contract,
    digest,
    forbidden_signatures,
    paths,
)

from poker_ai.cards import parse_card  # noqa: E402


def test_published_inventory_covers_every_inspected_input() -> None:
    data = contract(ROOT)
    old = data["all_prior_inspected_inputs_sha256"]
    assert len(old) == 91
    assert (
        sum(
            "known-turn-collision-medium-transfer/screen/attempts/" in name
            for name in old
        )
        == 34
    )
    excluded = forbidden_signatures(ROOT, data)
    assert excluded
    for name in old:
        board = json.loads((ROOT / name).read_bytes())["board"]
        assert rank_signature([parse_card(card) for card in board]) in excluded


def test_path_pairs_and_seed_do_not_create_duplicate_replications() -> None:
    grid = paths()
    assert len(grid) == 8
    assert [row.arm for row in grid] == [CONTROL, CANDIDATE] * 4
    assert [row.seed for row in grid] == [0] * 8
    assert [row.game for row in grid[::2]] == [row.game for row in grid[1::2]]


def test_each_public_template_and_position_are_preserved_without_scoring() -> None:
    data = contract(ROOT)
    rng = Generator(PCG64(917))
    board = [parse_card(card) for card in ("2s", "5h", "9c", "Qd")]
    for name in data["selection"]["strata"]:
        template_path = data["selection"]["template_by_stratum"][name]
        position = data["selection"]["position_by_stratum"][name]
        template = json.loads((ROOT / template_path).read_bytes())
        row = dict(
            name=name,
            texture="dry" if "dry" in name else "wet",
            template=template_path,
            position=position,
        )
        result = candidate(ROOT, row, board, rng, 200_000)
        seat = template["button"] if position == "ip" else 1 - template["button"]
        assert (result["actor"], result["hero"]) == (seat, seat)
        assert result["pot"] == template["pot"]
        assert result["stacks"] == template["stacks"]
        assert result["prefix_actions"] == template["prefix_actions"]
        assert len(result["ranges"]) == 2
        assert all(len(entries) == 5 for entries in result["ranges"])


def test_new_stage_requires_qualified_source_and_screen(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    observed: list[tuple[Path, str, str]] = []

    def archive(
        root: Path, folder: Path, status: str, fingerprint: str
    ) -> dict[str, object]:
        observed.append((folder.relative_to(root), status, fingerprint))
        return {}

    monkeypatch.setattr(gate, "require_archive", archive)
    with pytest.raises((KeyError, FileNotFoundError)):
        gate.require_frozen(ROOT, "f" * 64)
    assert observed == [
        (gate.SOURCE, "source_qualified", "f" * 64),
        (gate.SCREEN, "screen_selected", "f" * 64),
    ]


def test_zero_collision_first_input_is_selected_and_later_choice_rejected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan = {
        "selection": {
            "strata": ["low_dry_oop"],
            "max_candidates_per_stratum": 20,
            "whole_cap_seconds": 900,
            "max_tree_nodes": 200_000,
        }
    }
    monkeypatch.setattr(selector, "contract", lambda root: plan)
    monkeypatch.setattr(selector, "forbidden_signatures", lambda root, data: set())
    monkeypatch.setattr(selector, "GAMES", ("low_dry_oop",))
    board = ["2s", "5h", "9c", "Qd"]
    signature = rank_signature([parse_card(card) for card in board])
    path = tmp_path / SCREEN / "attempts" / "low_dry_oop-01.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"name": "low_dry_oop", "board": board}))
    row = dict(
        stratum="low_dry_oop",
        attempt=1,
        outcome="selected",
        turn_collided_exact_rows=0,
        river_collided_exact_rows=0,
        tree_nodes=100,
        file="attempts/low_dry_oop-01.json",
        sha256=digest(path),
        board_signature=signature,
    )
    result = dict(
        status="selected",
        no_policy_or_score_read=True,
        seconds=2.0,
        peak_rss_bytes=100_000_000,
        attempts=[row],
        selected=[row],
    )
    selector.validate_screen(tmp_path, result)
    later = dict(row, attempt=2, file="attempts/low_dry_oop-02.json")
    path.with_name("low_dry_oop-02.json").write_bytes(path.read_bytes())
    result["attempts"] = [row, later]
    result["selected"] = [later]
    with pytest.raises(ArithmeticError, match="first-eligible"):
        selector.validate_screen(tmp_path, result)


def test_raw_attempt_cannot_be_overwritten(tmp_path: Path) -> None:
    path = tmp_path / "attempt.json"
    selector.save(path, {"status": "attempted"})
    with pytest.raises(FileExistsError, match="retain"):
        selector.save(path, {"status": "replaced"})
    assert json.loads(path.read_bytes()) == {"status": "attempted"}
