"""One first-eligible score-free physical medium-turn cohort; no redraws."""

from __future__ import annotations

import json
import os
import resource
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
from numpy.random import PCG64, Generator
from river_generalization.selection import rank_signature, texture_matches
from river_strength.representation import build_river_candidate
from turn_exact_transfer.representation import exact_turn_candidate

from medium_dcfr_new_cohort.gate import (
    clean_head,
    require_source,
    source_fingerprint,
)
from medium_dcfr_new_cohort.plan import (
    FREEZE,
    GAMES,
    MAX_RSS,
    SELECTION_SEED,
    SPOT_FOLDER,
    TEMPLATES,
    contract,
    digest,
)
from poker_ai.abstraction.model import CardAbstraction
from poker_ai.cards import format_card, parse_card
from poker_ai.postflop.game import load_spot
from poker_ai.postflop.matrix import recall_violations
from poker_ai.postflop.river_distinctions import river_mask
from poker_ai.postflop.river_study import Deadline
from poker_ai.postflop.tree import SpotTree
from poker_ai.reproducibility import runtime_environment


def save(path: Path, value: dict[str, Any]) -> None:
    """Durably create a new attempt without replacing prior evidence."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    if path.exists() or temporary.exists():
        raise FileExistsError("retain earlier score-free selection evidence")
    with temporary.open("x") as stream:
        stream.write(
            json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n"
        )
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(path)


def event(path: Path, value: dict[str, Any]) -> None:
    """Flush every board draw and candidate before the next RNG call."""
    with path.open("a") as stream:
        stream.write(json.dumps(value, sort_keys=True, allow_nan=False) + "\n")
        stream.flush()
        os.fsync(stream.fileno())


def rss_bytes() -> int:
    value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return value if sys.platform == "darwin" else value * 1024


def forbidden_signatures(inventory: dict[str, Any]) -> set[tuple[tuple[int, ...], int]]:
    """Exclude pinned inputs and previously screened board-only draws."""
    signatures: set[tuple[tuple[int, ...], int]] = set()
    for row in inventory["files"]:
        board = [parse_card(card) for card in row["board"]]
        if len(board) != 4 or len(set(board)) != 4:
            raise ArithmeticError("prior exclusion board invalid")
        signatures.add(rank_signature(board))
    signatures.update(
        (tuple(row["flop_ranks"]), row["turn_rank"])
        for row in inventory["screened_signatures"]
    )
    return signatures


def first_board(
    rng: Generator,
    forbidden: set[tuple[tuple[int, ...], int]],
    texture: str,
    name: str,
    events: Path,
    deadline: Deadline,
) -> tuple[list[int], int]:
    """Stop at the first legal board, retaining every rejection reason."""
    for draw in range(1, 10_001):
        deadline.check()
        board = [int(card) for card in rng.choice(52, 4, replace=False)]
        signature = rank_signature(board)
        ranks = [card // 4 + 2 for card in board]
        if len(set(ranks)) != 4:
            reason = "duplicate_rank"
        elif not texture_matches(board, texture):
            reason = "texture"
        elif signature in forbidden:
            reason = "excluded_signature"
        else:
            reason = "selected"
        event(
            events,
            dict(
                kind="board_draw",
                stratum=name,
                draw=draw,
                board=[format_card(card) for card in board],
                signature=signature,
                reason=reason,
            ),
        )
        # A later stratum cannot reuse even a board screened and rejected here.
        forbidden.add(signature)
        if reason == "selected":
            return board, draw
    raise ArithmeticError("fixed 10,000-draw stratum cap exhausted")


def candidate(
    root: Path, name: str, board: list[int], rng: Generator
) -> dict[str, Any]:
    """Copy the public template and draw five disjoint combos per seat once."""
    texture = "dry" if "_dry_" in name else "wet"
    template, expected = TEMPLATES[texture]
    if digest(root / template) != expected:
        raise ArithmeticError("pinned public template changed")
    raw: dict[str, Any] = json.loads((root / template).read_bytes())
    public = {
        key: raw[key]
        for key in (
            "starting_stacks",
            "button",
            "blinds",
            "prefix_actions",
            "pot",
            "stacks",
            "actor",
            "hero",
            "action_abstraction",
            "range_conditioning",
        )
    }
    available = np.array([card for card in range(52) if card not in board])
    holes = [int(card) for card in rng.choice(available, 20, replace=False)]
    weights = [int(weight) for weight in rng.integers(1, 4, size=10)]
    raw.update(
        name=name,
        board=[format_card(card) for card in board],
        ranges=[
            [
                dict(
                    cards=[
                        format_card(holes[10 * seat + 2 * combo + offset])
                        for offset in (0, 1)
                    ],
                    weight=weights[5 * seat + combo],
                )
                for combo in range(5)
            ]
            for seat in range(2)
        ],
        max_tree_nodes=200_000,
    )
    if (
        any(raw[key] != value for key, value in public.items())
        or raw["texture"] != texture
    ):
        raise ArithmeticError("public template changed during physical selection")
    return raw


def structural_check(root: Path, path: Path) -> dict[str, Any]:
    """Validate the sole candidate without policy, score or reference input."""
    source = SpotTree.build(load_spot(path))
    model = CardAbstraction.load(root / "results/card-models/potential-8.json")
    q8 = build_river_candidate(source, model)
    exact = exact_turn_candidate(source, q8)
    spot = source.spot
    if (
        spot.pot != 36
        or spot.stacks != (182, 182)
        or len(spot.joint) != 25
        or spot.worlds != 44 * 25
        or abs(sum(weight for _, _, weight in spot.joint) - 1) > 1e-10
        or q8.source is not source
        or exact.source is not source
        or len(exact.player) != len(q8.player)
        or not np.array_equal(exact.player, q8.player)
        or not np.array_equal(exact.children, q8.children)
        or not np.array_equal(exact.valid, q8.valid)
        or not np.array_equal(exact.chance_edges, q8.chance_edges)
        or not np.array_equal(exact.terminal_values, q8.terminal_values)
        or exact.node_actions != q8.node_actions
        or len(exact.player) > 200_000
        or not len(exact.keys)
        or not (river_mask(exact, 0).any() or river_mask(exact, 1).any())
        or recall_violations(exact)
        or rss_bytes() >= MAX_RSS
    ):
        raise ArithmeticError("sole physical candidate structural gate failed")
    for first, second, _ in spot.joint:
        cards = spot.board + spot.ranges[0][first].cards + spot.ranges[1][second].cards
        if len(set(cards)) != 8:
            raise ArithmeticError("joint range contains blocked cards")
    return dict(
        tree_nodes=len(exact.player),
        exact_information_rows=len(exact.keys),
        q8_information_rows=len(q8.keys),
        recall_violations=0,
        peak_rss_bytes=rss_bytes(),
    )


def select(root: Path, output: Path) -> None:
    """Run the one four-stratum stream under the unchanged whole cap."""
    inventory = contract(root)
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    require_source(root, fingerprint)
    if (root / FREEZE).exists() or (root / SPOT_FOLDER).exists():
        raise FileExistsError("retain prior frozen physical cohort")
    deadline = Deadline(780)
    started = time.perf_counter()
    output.mkdir(parents=True, exist_ok=False)
    save(
        output / "started.json",
        dict(
            status="started",
            head=head,
            source_fingerprint=fingerprint,
            runtime=runtime_environment(),
            no_policy_score_or_reference_read=True,
        ),
    )
    events = output / "events.jsonl"
    chosen: list[dict[str, Any]] = []
    rng = Generator(PCG64(SELECTION_SEED))
    try:
        forbidden = forbidden_signatures(inventory)
        for name in GAMES:
            deadline.check()
            texture = "dry" if "_dry_" in name else "wet"
            board, draws = first_board(rng, forbidden, texture, name, events, deadline)
            raw = candidate(root, name, board, rng)
            path = output / "attempts" / f"{name}.json"
            save(path, raw)
            event(
                events,
                dict(
                    kind="candidate_saved",
                    stratum=name,
                    file=path.relative_to(output).as_posix(),
                    sha256=digest(path),
                ),
            )
            structure = structural_check(root, path)
            row = dict(
                name=name,
                texture=texture,
                board_draws=draws,
                board_signature=rank_signature(board),
                file=path.relative_to(output).as_posix(),
                sha256=digest(path),
                **structure,
            )
            chosen.append(row)
            event(events, dict(kind="candidate_selected", **row))
            deadline.check()
        save(
            output / "result.json",
            dict(
                status="selected",
                head=head,
                source_fingerprint=fingerprint,
                selection_seed=SELECTION_SEED,
                selected=chosen,
                no_policy_score_or_reference_read=True,
                seconds=time.perf_counter() - started,
                peak_rss_bytes=rss_bytes(),
            ),
        )
    except BaseException as error:
        save(
            output / "failure.json",
            dict(
                status="failed_retained",
                head=head,
                source_fingerprint=fingerprint,
                selection_seed=SELECTION_SEED,
                selected=chosen,
                failure=dict(type=type(error).__name__, reason=str(error)),
                seconds=time.perf_counter() - started,
                peak_rss_bytes=rss_bytes(),
            ),
        )
        raise


def freeze(root: Path, raw: Path) -> None:
    """Package exactly the saved selected inputs, without another RNG draw."""
    clean_head(root)
    result: dict[str, Any] = json.loads((raw / "result.json").read_bytes())
    if (
        result["status"] != "selected"
        or result["selection_seed"] != SELECTION_SEED
        or result["source_fingerprint"] != source_fingerprint(root)
        or [row["name"] for row in result["selected"]] != list(GAMES)
        or (root / FREEZE).exists()
        or (root / SPOT_FOLDER).exists()
    ):
        raise ArithmeticError("complete fixed selection absent or already frozen")
    (root / SPOT_FOLDER).mkdir(parents=True, exist_ok=False)
    spots = []
    for row in result["selected"]:
        source = raw / row["file"]
        if digest(source) != row["sha256"]:
            raise ArithmeticError("selected raw candidate changed")
        target = root / SPOT_FOLDER / f"{row['name']}.json"
        target.write_bytes(source.read_bytes())
        spots.append(
            dict(
                name=row["name"],
                path=target.relative_to(root).as_posix(),
                sha256=digest(target),
            )
        )
    save(
        root / FREEZE,
        dict(
            status="selected",
            selection_seed=SELECTION_SEED,
            source_fingerprint=result["source_fingerprint"],
            spots=spots,
            selection_result_sha256=digest(raw / "result.json"),
        ),
    )
