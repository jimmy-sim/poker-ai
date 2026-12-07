"""One isolated saved-policy child for score-blind profile or exact roots."""

from __future__ import annotations

import json
import math
import os
import resource
import sys
import time
from pathlib import Path
from typing import Any

from high_spr_fixed_returns.core import (
    STYLES,
    checked_game,
    exact_hero_return,
    fixed_policy,
)
from high_spr_fixed_returns.plan import contract, load_policy

MAX_RSS = 1_500_000_000


def rss_bytes() -> int:
    """Peak process RSS bytes on macOS; Linux reports KiB."""
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return int(peak * (1 if sys.platform == "darwin" else 1024))


def save_new(path: Path, record: dict[str, Any]) -> None:
    """Persist each complete or failed child without overwriting evidence."""
    temporary = path.with_suffix(path.suffix + ".tmp")
    if path.exists() or temporary.exists():
        raise FileExistsError("existing fixed-return child record retained")
    with temporary.open("w") as stream:
        json.dump(record, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(path)


def forward_root(tree: object, policy: object, hero: int) -> tuple[float, float]:
    """Independently traverse a policy's tree for the audit ledger."""
    from poker_ai.postflop.tree import Policy, SpotTree

    if not isinstance(tree, SpotTree) or not isinstance(policy, tuple):
        raise TypeError("audit requires a concrete spot tree and policy")
    rows: Policy = policy
    tree.validate_policy(rows)
    stack = [(0, 1.0)]
    total = 0.0
    terminal_mass = 0.0
    while stack:
        node, weight = stack.pop()
        state = tree.states[node]
        if state.terminal:
            terminal_mass += weight
            total += weight * state.payoff
        else:
            probabilities = (
                tree.chance_probabilities[node]
                if state.chance
                else rows[tree.information[node]]
            )
            stack.extend(
                (child, weight * probability)
                for child, probability in zip(
                    tree.children[node], probabilities, strict=True
                )
                if probability > 0
            )
    if abs(terminal_mass - 1) > 1e-10:
        raise ArithmeticError("independent terminal mass differs from one")
    return (total if hero == 0 else -total), terminal_mass


def run_child(root: Path, stage: str, index: int) -> dict[str, Any]:
    """Load one policy once; score only in own/audit, never in profile."""
    if stage not in ("profile", "own", "audit") or index not in range(8):
        raise ValueError("outside fixed stage/path grid")
    started = time.perf_counter()
    data = contract(root)
    game = data["policies"][index]["spot"]
    hero = data["hero_seat_by_spot"][game]
    tree, saved, exploitability = load_policy(
        root, data, index, with_published_score=stage != "profile"
    )
    if rss_bytes() >= MAX_RSS:
        raise MemoryError("strict child RSS cap reached during cold load")
    record: dict[str, Any] = {
        "stage": stage,
        "path_index": index,
        "spot": game,
        "arm": data["policies"][index]["arm"],
        "policy_sha256": data["policies"][index]["policy_sha256"],
        "hero_seat": hero,
        "cold_load_seconds": time.perf_counter() - started,
        "cold_load_rss_bytes": rss_bytes(),
    }
    if stage == "profile":
        return {**record, "status": "completed", "peak_rss_bytes": rss_bytes()}
    if exploitability is None:
        raise ArithmeticError("published scalar missing from exact-return child")
    checked_game(tree, game, hero)
    cells: dict[str, Any] = {}
    for style in STYLES:
        policy = fixed_policy(tree, saved, hero, style)
        value, mass = (
            exact_hero_return(tree, policy, hero)
            if stage == "own"
            else forward_root(tree, policy, hero)
        )
        if not math.isfinite(value) or abs(mass - 1) > 1e-10:
            raise ArithmeticError("invalid exact return or probability mass")
        cells[style] = {"hero_return_chips": value, "terminal_mass": mass}
        if rss_bytes() >= MAX_RSS:
            raise MemoryError("strict child RSS cap reached during exact return")
    return {
        **record,
        "status": "completed",
        "published_exploitability_chips": exploitability,
        "cells": cells,
        "seconds": time.perf_counter() - started,
        "peak_rss_bytes": rss_bytes(),
    }
