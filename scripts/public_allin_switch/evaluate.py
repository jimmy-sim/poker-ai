"""Exact fixed-opponent returns and restricted-game score for the frozen switch.

All returns are seat-1 net chips per original weighted deal. The opponent sees
only seat 0's legal observation. This module has no training or solver input.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from exact_dry_b_other_opponents import opponent_distribution
from saved_policy_capability.spot import (
    ARM,
    CONTROL_ARM,
    OWN_PATH,
    SPOTS,
    _authenticated_tree,
    _read_policy,
    observation_actions,
)

from poker_ai.postflop.matrix import MatrixTree
from poker_ai.postflop.tree import Policy, SpotTree
from poker_ai.toy.analysis import evaluate as evaluate_exploitability

from .policy import STYLES, Rows, Style, hybrid_policy

TOLERANCE = 1e-9
POT = 36


def checked_game(tree: SpotTree) -> None:
    """Check normalized original chance, legal rivers and zero-sum terminals."""
    spot = tree.spot
    if (
        spot.pot != POT
        or spot.stacks != (182, 182)
        or spot.worlds != 44 * len(spot.joint)
    ):
        raise ArithmeticError("original spot geometry changed")
    if abs(math.fsum(weight for _, _, weight in spot.joint) - 1) > 1e-10:
        raise ArithmeticError("joint range mass changed")
    for first, second, _ in spot.joint:
        cards = spot.board + spot.ranges[0][first].cards + spot.ranges[1][second].cards
        if len(set(cards)) != 8:
            raise ArithmeticError("joint range contains blocked cards")
    for state in tree.states:
        if state.chance and abs(math.fsum(state.chance_probabilities) - 1) > 1e-10:
            raise ArithmeticError("chance row does not normalize")
        if state.terminal:
            if state.dealer is None or state.payoff != -state.dealer.net_payoffs[1]:
                raise ArithmeticError("terminal payout differs from zero-sum ledger")


def fixed_opponent_policy(tree: SpotTree, bot: Policy, style: Style) -> Policy:
    """Replace only seat-0 rows with PR157's frozen legal-action rule."""
    tree.validate_policy(bot)
    if style not in STYLES:
        raise ValueError("unknown frozen style")
    result: list[tuple[float, ...]] = []
    for info, (owner, menu) in enumerate(zip(tree.owners, tree.menus, strict=True)):
        state = tree.states[tree.representatives[info]]
        if state.dealer is None:
            raise ArithmeticError("decision has no dealer")
        observed = state.dealer.observe(owner)
        concrete = observation_actions(observed, tree.spot.rules.action_abstraction)
        if tuple(code for code, _ in concrete) != menu:
            raise ArithmeticError("observation/menu mismatch")
        if owner == 1:
            result.append(bot[info])
        elif style == "uniform":
            result.append((1 / len(menu),) * len(menu))
        else:
            result.append(opponent_distribution(tree, info, style))
    policy = tuple(result)
    tree.validate_policy(policy)
    return policy


def exact_return_and_switch_reach(
    tree: SpotTree, policy: Policy, selected: tuple[bool, ...]
) -> tuple[float, float]:
    """Return exact root chips and expected switched seat-1 decision visits."""
    if len(selected) != len(tree.keys):
        raise ArithmeticError("switch mask length mismatch")
    values = tree.values(policy)
    reaches = tree.reaches(policy)
    mass = math.fsum(
        reaches[i] for i, state in enumerate(tree.states) if state.terminal
    )
    if abs(mass - 1) > 1e-10:
        raise ArithmeticError("terminal mass differs from one")
    forward = math.fsum(
        reaches[i] * -state.payoff
        for i, state in enumerate(tree.states)
        if state.terminal
    )
    root = -values[0]
    if abs(root - forward) > TOLERANCE:
        raise ArithmeticError("forward/backward return mismatch")
    switched = math.fsum(
        reaches[i]
        for i, state in enumerate(tree.states)
        if not state.terminal
        and not state.chance
        and state.actor == 1
        and selected[tree.information[i]]
    )
    return root, switched


def published_exploitability(root: Path, path_index: int, readout: str) -> float:
    """Reuse PR137's source-qualified 80m own scalar, without rescoring D/S."""
    summary = json.loads(
        (root / OWN_PATH / f"study/path{path_index:02d}/summary.json").read_bytes()
    )
    captures = [
        row
        for row in summary["captures"]
        if row["metadata"]["work_label"] == 80_000_000
        and row["metadata"]["readout"] == readout
    ]
    if len(captures) != 1:
        raise ArithmeticError("PR137 final score missing or duplicated")
    value = float(captures[0]["score"]["metrics"]["exact_exploitability_chips"])
    if not math.isfinite(value) or value < 0:
        raise ArithmeticError("invalid PR137 score")
    return value


def published_dry_b_control(root: Path, style: Style) -> tuple[float, float]:
    """Read immutable PR163/165 own values for dry B; do not rerun controls."""
    path = (
        root / "results/dry-b-full-uniform/own/exact.json"
        if style == "uniform"
        else root / "results/dry-b-other-opponents/own" / f"{style}.json"
    )
    record = json.loads(path.read_bytes())
    spec = SPOTS["dry-b"]
    if (
        record["candidate_policy_sha256"] != spec.candidate_sha256
        or record["signed_policy_sha256"] != spec.control_sha256
    ):
        raise ArithmeticError("published dry-B control policy identity changed")
    return float(record["candidate_chips"]), float(record["signed_chips"])


def load_spot(
    root: Path, name: str
) -> tuple[MatrixTree, Rows, Rows, Policy, tuple[bool, ...]]:
    """Authenticate original source, archive, game and both pinned policy bytes."""
    spec, matrix = _authenticated_tree(root, name)
    candidate = _read_policy(
        root, matrix, spec, spec.candidate_index, ARM, "average", spec.candidate_sha256
    )
    signed = _read_policy(
        root,
        matrix,
        spec,
        spec.control_index,
        CONTROL_ARM,
        "linear_average",
        spec.control_sha256,
    )
    checked_game(matrix.source)
    hybrid, selected = hybrid_policy(matrix.source, candidate.rows, signed.rows)
    return matrix, candidate.rows, signed.rows, hybrid, selected


def score_spot(
    root: Path,
    name: str,
    matrix: MatrixTree,
    dcfr: Rows,
    signed: Rows,
    hybrid: Policy,
    selected: tuple[bool, ...],
) -> dict[str, Any]:
    """Score one fixed spot only after source, proof, profile and admission gates."""
    tree = matrix.source
    d = tuple(dcfr[key][1] for key in tree.keys)
    s = tuple(signed[key][1] for key in tree.keys)
    score_h = evaluate_exploitability(matrix, matrix.dense_exact(hybrid)).exploitability
    spec = SPOTS[name]
    score_d = published_exploitability(root, spec.candidate_index, "average")
    score_s = published_exploitability(root, spec.control_index, "linear_average")
    cells: dict[str, Any] = {}
    for style in STYLES:
        h_value, switched = exact_return_and_switch_reach(
            tree, fixed_opponent_policy(tree, hybrid, style), selected
        )
        if name == "dry-b":
            d_value, s_value = published_dry_b_control(root, style)
        else:
            d_value, _ = exact_return_and_switch_reach(
                tree, fixed_opponent_policy(tree, d, style), selected
            )
            s_value, _ = exact_return_and_switch_reach(
                tree, fixed_opponent_policy(tree, s, style), selected
            )
        cells[style] = {
            "dcfr_chips": d_value,
            "signed_chips": s_value,
            "hybrid_chips": h_value,
            "hybrid_minus_dcfr_chips": h_value - d_value,
            "hybrid_minus_signed_chips": h_value - s_value,
            "switched_decision_visits": switched,
        }
    return {
        "spot": name,
        "candidate_sha256": spec.candidate_sha256,
        "signed_sha256": spec.control_sha256,
        "source_fingerprint": (
            "ad16e64a5bac9bc496c61bc46423b79bf5b2b53bc6b8738a0aada6d7c5601449"
        ),
        "exploitability_chips": {"dcfr": score_d, "signed": score_s, "hybrid": score_h},
        "selected_information_rows": sum(selected),
        "cells": cells,
    }
