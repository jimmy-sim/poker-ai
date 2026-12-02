"""One-time score-free physical board/range selection with no replacement."""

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

from dcfr_high_spr_80m_new_physical.gate import (
    SOURCE,
    clean_head,
    require_archive,
    source_fingerprint,
)
from dcfr_high_spr_80m_new_physical.plan import (
    FREEZE,
    GAMES,
    MAX_RSS,
    SPOTS,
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
    """Write a new flushed record without overwriting a prior attempt."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    if path.exists() or temporary.exists():
        raise FileExistsError("retain previous high-SPR selection evidence")
    with temporary.open("x") as stream:
        stream.write(
            json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n"
        )
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(path)


def event(path: Path, value: dict[str, Any]) -> None:
    """Persist each drawn board, rejection and selected spot immediately."""
    with path.open("a") as stream:
        stream.write(json.dumps(value, sort_keys=True, allow_nan=False) + "\n")
        stream.flush()
        os.fsync(stream.fileno())


def rss_bytes() -> int:
    """Return process high-water RSS in platform units converted to bytes."""
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (
        1 if sys.platform == "darwin" else 1024
    )


def forbidden_signatures(
    root: Path, data: dict[str, Any]
) -> set[tuple[tuple[int, ...], int]]:
    """Use all 99 pinned four-card boards, including the known PR #141 cohort."""
    result: set[tuple[tuple[int, ...], int]] = set()
    for name, expected in data["excluded_input_sha256"].items():
        path = root / name
        if path.is_symlink() or digest(path) != expected:
            raise ArithmeticError("pinned prior physical input changed: " + name)
        raw: dict[str, Any] = json.loads(path.read_bytes())
        board = [parse_card(card) for card in raw["board"]]
        if len(board) != 4 or len(set(board)) != 4:
            raise ArithmeticError("prior input board inventory invalid: " + name)
        result.add(rank_signature(board))
    return result


def draw_candidate(
    root: Path,
    name: str,
    board: list[int],
    rng: Generator,
    data: dict[str, Any],
) -> dict[str, Any]:
    """Copy the known public template and draw exactly two combos per seat."""
    texture = "dry" if "_dry_" in name else "wet"
    template = data["selection"]["template_by_texture"][texture]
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
    holes = [int(card) for card in rng.choice(available, 8, replace=False)]
    weights = [int(weight) for weight in rng.integers(1, 4, size=4)]
    raw.update(
        name=name,
        board=[format_card(card) for card in board],
        ranges=[
            [
                dict(
                    cards=[
                        format_card(holes[4 * seat + 2 * combo + offset])
                        for offset in (0, 1)
                    ],
                    weight=weights[2 * seat + combo],
                )
                for combo in range(2)
            ]
            for seat in range(2)
        ],
        max_tree_nodes=data["selection"]["max_tree_nodes"],
    )
    if any(raw[key] != value for key, value in public.items()):
        raise ArithmeticError("known high-SPR public template changed")
    if raw["texture"] != texture:
        raise ArithmeticError("physical texture/template mismatch")
    return raw


def first_acceptable_board(
    rng: Generator,
    forbidden: set[tuple[tuple[int, ...], int]],
    texture: str,
    name: str,
    maximum_draws: int,
    events: Path,
    deadline: Deadline,
) -> tuple[list[int], tuple[tuple[int, ...], int], int]:
    """Log every draw and use the first eligible board without replacement."""
    for draw in range(1, maximum_draws + 1):
        deadline.check()
        proposed = [int(card) for card in rng.choice(52, 4, replace=False)]
        ranks = [card // 4 + 2 for card in proposed]
        signature = rank_signature(proposed)
        if len(set(ranks)) != 4:
            reason = "duplicate_rank"
        elif not texture_matches(proposed, texture):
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
                board=[format_card(card) for card in proposed],
                signature=signature,
                reason=reason,
            ),
        )
        if reason == "selected":
            forbidden.add(signature)
            return proposed, signature, draw
    raise ArithmeticError("fixed board-draw cap exhausted")


def structural_check(root: Path, path: Path, data: dict[str, Any]) -> dict[str, Any]:
    """Check a saved candidate without reading policy or strength outcomes."""
    source = SpotTree.build(load_spot(path))
    model = CardAbstraction.load(root / "results/card-models/potential-8.json")
    q8 = build_river_candidate(source, model)
    exact = exact_turn_candidate(source, q8)
    if (
        q8.source is not source
        or exact.source is not source
        or len(exact.player) != len(q8.player)
        or not np.array_equal(exact.player, q8.player)
        or not np.array_equal(exact.children, q8.children)
        or not np.array_equal(exact.valid, q8.valid)
        or not np.array_equal(exact.chance_edges, q8.chance_edges)
        or not np.array_equal(exact.terminal_values, q8.terminal_values)
        or exact.node_actions != q8.node_actions
        or len(exact.player) > data["selection"]["max_tree_nodes"]
        or recall_violations(exact)
        or not len(exact.keys)
        or not (river_mask(exact, 0).any() or river_mask(exact, 1).any())
        or rss_bytes() >= MAX_RSS
    ):
        raise ArithmeticError("one-candidate physical structural gate failed")
    return dict(
        tree_nodes=len(exact.player),
        exact_information_rows=len(exact.keys),
        q8_information_rows=len(q8.keys),
        recall_violations=0,
        peak_rss_bytes=rss_bytes(),
    )


def select(root: Path, output: Path) -> None:
    """Draw exactly four score-free candidates once under the fixed cap."""
    data = contract(root)
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    require_archive(root, root / SOURCE, "source_qualified", fingerprint)
    if any(
        path.exists() or path.is_symlink() for path in (root / FREEZE, root / SPOTS)
    ):
        raise FileExistsError("retain prior high-SPR physical cohort")
    select_rule = data["selection"]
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
    selected: list[dict[str, Any]] = []
    rng = Generator(PCG64(select_rule["seed"]))
    try:
        forbidden = forbidden_signatures(root, data)
        for name in GAMES:
            texture = "dry" if "_dry_" in name else "wet"
            board, signature, draws = first_acceptable_board(
                rng,
                forbidden,
                texture,
                name,
                select_rule["board_draws_per_stratum_max"],
                events,
                deadline,
            )
            candidate = draw_candidate(root, name, board, rng, data)
            path = output / "attempts" / f"{name}.json"
            save(path, candidate)
            event(
                events,
                dict(
                    kind="candidate_saved",
                    stratum=name,
                    file=path.relative_to(output).as_posix(),
                    sha256=digest(path),
                ),
            )
            structure = structural_check(root, path, data)
            row = dict(
                name=name,
                texture=texture,
                board_draws=draws,
                board_signature=signature,
                file=path.relative_to(output).as_posix(),
                sha256=digest(path),
                **structure,
            )
            selected.append(row)
            event(events, dict(kind="candidate_selected", **row))
            deadline.check()
        save(
            output / "result.json",
            dict(
                status="selected",
                head=head,
                source_fingerprint=fingerprint,
                selection_seed=select_rule["seed"],
                selected=selected,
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
                selection_seed=select_rule["seed"],
                selected=selected,
                seconds=time.perf_counter() - started,
                peak_rss_bytes=rss_bytes(),
                failure=dict(type=type(error).__name__, reason=str(error)),
            ),
        )
        raise
