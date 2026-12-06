"""Exact complete saved-policy dry-B returns against the frozen uniform opponent.

Seat 1's root-chip value is minus the spot tree's seat-0 payoff. No sampling,
training or reference output enters this data-only calculation.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
import resource
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from poker_ai.cards import format_card, parse_card
from poker_ai.postflop.tree import Policy, SpotTree

sys.path.insert(0, str(Path(__file__).resolve().parent))

from saved_policy_capability.evaluate import root_return  # noqa: E402
from saved_policy_capability.spot import (  # noqa: E402
    _authenticated_tree,
    _read_policy,
    observation_actions,
)

CAP_SECONDS = 600.0
CAP_RSS_BYTES = 1_500_000_000
MASS_TOLERANCE = 1e-10
CHIP_TOLERANCE = 1e-9
K_HAND = tuple(sorted((parse_card("Kh"), parse_card("5d"))))
PR161_CONDITIONAL = -20.40325654232101
PR161_ROOT = -0.6801085514107004


def rss_bytes() -> int:
    """Return peak resident bytes on macOS or Linux."""
    peak = int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    return peak * 1024 if platform.system() == "Linux" else peak


def guard(started: float) -> None:
    if time.monotonic() - started >= CAP_SECONDS:
        raise TimeoutError("fixed 600-second complete-policy cap reached")
    if rss_bytes() >= CAP_RSS_BYTES:
        raise MemoryError("fixed 1.5-billion-byte RSS cap reached")


def full_policy(
    tree: SpotTree, rows: dict[str, tuple[tuple[int, ...], tuple[float, ...]]]
) -> Policy:
    """Map acting-observation rows; use the PR157 uniform legal opponent."""
    if set(rows) != set(tree.keys):
        raise ArithmeticError("missing, extra or duplicate saved observation row")
    result = []
    for info, (key, menu, owner) in enumerate(
        zip(tree.keys, tree.menus, tree.owners, strict=True)
    ):
        state = tree.states[tree.representatives[info]]
        if state.dealer is None:
            raise ArithmeticError("decision representative has no dealer")
        observed = state.dealer.observe(owner)
        concrete = observation_actions(observed, tree.spot.rules.action_abstraction)
        if tuple(code for code, _ in concrete) != menu:
            raise ArithmeticError("observed supported legal menu changed")
        if owner == 0:
            result.append((1.0 / len(menu),) * len(menu))
        else:
            saved_menu, probabilities = rows[key]
            if saved_menu != menu:
                raise ArithmeticError("saved action ordering changed")
            result.append(probabilities)
    policy = tuple(result)
    tree.validate_policy(policy)
    return policy


def decompose(
    tree: SpotTree, candidate: Policy, signed: Policy, *, require_pr161: bool = True
) -> dict[str, Any]:
    """Use candidate reach and signed continuation in the exact telescoping identity."""
    tree.validate_policy(candidate)
    tree.validate_policy(signed)
    for owner, d, s in zip(tree.owners, candidate, signed, strict=True):
        if owner == 0 and d != s:
            raise ArithmeticError("opponent policies differ")
    signed_values = tree.values(signed)
    candidate_values = tree.values(candidate)
    candidate_reach = tree.reaches(candidate)
    signed_reach = tree.reaches(signed)
    if (
        abs(
            sum(
                p
                for p, state in zip(candidate_reach, tree.states, strict=True)
                if state.terminal
            )
            - 1
        )
        > MASS_TOLERANCE
    ):
        raise ArithmeticError("candidate terminal reach mass changed")
    if (
        abs(
            sum(
                p
                for p, state in zip(signed_reach, tree.states, strict=True)
                if state.terminal
            )
            - 1
        )
        > MASS_TOLERANCE
    ):
        raise ArithmeticError("signed terminal reach mass changed")
    rows: list[dict[str, Any]] = []
    for info, (owner, menu) in enumerate(zip(tree.owners, tree.menus, strict=True)):
        if owner != 1:
            continue
        node = tree.representatives[info]
        state = tree.states[node]
        assert state.dealer is not None
        observation = state.dealer.observe(1)
        rows.append(
            {
                "info": info,
                "key": tree.keys[info],
                "street": "turn" if len(observation.board) == 4 else "river",
                "hand": [format_card(c) for c in observation.hole_cards],
                "board": [format_card(c) for c in observation.board],
                "pot": observation.pot,
                "call_amount": observation.legal_actions.call_amount
                if observation.legal_actions is not None
                else None,
                "actions": [
                    {"code": code, "kind": action.kind.value, "amount": action.amount}
                    for code, action in observation_actions(
                        observation, tree.spot.rules.action_abstraction
                    )
                ],
                "candidate_probabilities": candidate[info],
                "signed_probabilities": signed[info],
                "reach": 0.0,
                "weighted_action_values": [0.0] * len(menu),
            }
        )
    row_by_info = {row["info"]: row for row in rows}
    for node, state in enumerate(tree.states):
        if state.terminal or state.chance or state.actor != 1:
            continue
        reach = candidate_reach[node]
        if reach == 0:
            continue
        info = tree.information[node]
        row = row_by_info[info]
        row["reach"] += reach
        for column, child in enumerate(tree.children[node]):
            row["weighted_action_values"][column] += reach * -signed_values[child]
    for row in rows:
        reach = row["reach"]
        weighted = row.pop("weighted_action_values")
        row["conditional_action_values"] = (
            [v / reach for v in weighted] if reach else [None] * len(weighted)
        )
        info = row["info"]
        row["component_chips"] = math.fsum(
            (d - s) * v
            for d, s, v in zip(candidate[info], signed[info], weighted, strict=True)
        )
    candidate_root = -candidate_values[0]
    signed_root = -signed_values[0]
    difference = candidate_root - signed_root
    components = math.fsum(row["component_chips"] for row in rows)
    if abs(components - difference) > CHIP_TOLERANCE:
        raise ArithmeticError("decision contributions do not reconcile to root return")
    forward_candidate = math.fsum(
        reach * -state.payoff
        for reach, state in zip(candidate_reach, tree.states, strict=True)
        if state.terminal
    )
    forward_signed = math.fsum(
        reach * -state.payoff
        for reach, state in zip(signed_reach, tree.states, strict=True)
        if state.terminal
    )
    if (
        max(abs(forward_candidate - candidate_root), abs(forward_signed - signed_root))
        > CHIP_TOLERANCE
    ):
        raise ArithmeticError("forward terminal payoff disagrees with backward value")
    streets = {
        street: math.fsum(
            row["component_chips"] for row in rows if row["street"] == street
        )
        for street in ("turn", "river")
    }
    k_rows = [
        row
        for row in rows
        if tuple(sorted(parse_card(c) for c in row["hand"])) == K_HAND
        and row["street"] == "turn"
        and row["board"] == ["5c", "8s", "Jh", "9c"]
        and row["call_amount"] == 182
        and [a["code"] for a in row["actions"]] == [0, 1]
    ]
    k = None
    if require_pr161:
        if len(k_rows) != 1:
            raise ArithmeticError("PR161 K♥5♦ node missing or ambiguous")
        k = k_rows[0]
        if (
            abs(k["reach"] - 1 / 30) > MASS_TOLERANCE
            or abs(k["component_chips"] - PR161_ROOT) > CHIP_TOLERANCE
        ):
            raise ArithmeticError("PR161 root-weighted node does not reconcile")
        if abs(k["component_chips"] / k["reach"] - PR161_CONDITIONAL) > CHIP_TOLERANCE:
            raise ArithmeticError("PR161 conditional node does not reconcile")
    return {
        "candidate_chips": candidate_root,
        "signed_chips": signed_root,
        "difference_chips": difference,
        "candidate_initial_pots": candidate_root / 36,
        "signed_initial_pots": signed_root / 36,
        "difference_initial_pots": difference / 36,
        "component_sum_chips": components,
        "street_components_chips": streets,
        "forward_candidate_chips": forward_candidate,
        "forward_signed_chips": forward_signed,
        "terminal_mass_candidate": sum(
            p for p, s in zip(candidate_reach, tree.states, strict=True) if s.terminal
        ),
        "terminal_mass_signed": sum(
            p for p, s in zip(signed_reach, tree.states, strict=True) if s.terminal
        ),
        "pr161_row": k,
        "rows": rows,
    }


def calculate(root: Path, started: float) -> dict[str, Any]:
    from saved_policy_capability.spot import ARM, CONTROL_ARM, SPOTS

    spec, matrix = _authenticated_tree(root, "dry-b")
    guard(started)
    candidate_saved = _read_policy(
        root, matrix, spec, spec.candidate_index, ARM, "average", spec.candidate_sha256
    )
    signed_saved = _read_policy(
        root,
        matrix,
        spec,
        spec.control_index,
        CONTROL_ARM,
        "linear_average",
        spec.control_sha256,
    )
    source = matrix.source
    if (
        source.spot != candidate_saved.spot
        or source.spot != signed_saved.spot
        or source.spot.board != SPOTS["dry-b"].board
    ):
        raise ArithmeticError("authenticated spot identity differs")
    if abs(math.fsum(p for _, _, p in source.spot.joint) - 1) > MASS_TOLERANCE:
        raise ArithmeticError("weighted joint range does not normalize")
    if any(
        len(
            set(
                source.spot.board
                + source.spot.ranges[0][i].cards
                + source.spot.ranges[1][j].cards
            )
        )
        != 8
        for i, j, _ in source.spot.joint
    ):
        raise ArithmeticError("joint range includes blocked cards")
    if source.spot.worlds != 44 * len(source.spot.joint):
        raise ArithmeticError("river count changed")
    candidate = full_policy(source, dict(candidate_saved.rows))
    signed = full_policy(source, dict(signed_saved.rows))
    guard(started)
    result = decompose(source, candidate, signed)
    guard(started)
    for state in source.states:
        if state.terminal:
            if (
                int(state.payoff) != state.payoff
                or state.dealer is None
                or root_return(state) != -state.payoff
            ):
                raise ArithmeticError("terminal payout or conservation changed")
    guard(started)
    result.update(
        {
            "schema": "dry-b-full-uniform-v1",
            "game": source.spot.name,
            "candidate_policy_sha256": candidate_saved.policy_sha256,
            "signed_policy_sha256": signed_saved.policy_sha256,
            "joint_pairs": len(source.spot.joint),
            "river_worlds": source.spot.worlds,
            "tree_nodes": len(source.states),
            "information_rows": len(source.keys),
            "runtime_seconds": time.monotonic() - started,
            "peak_rss_bytes": rss_bytes(),
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "lock_sha256": hashlib.sha256((root / "uv.lock").read_bytes()).hexdigest(),
            "source_commit": subprocess.check_output(
                ["git", "rev-parse", "HEAD"], cwd=root, text=True
            ).strip(),
            "dirty": bool(
                subprocess.check_output(
                    ["git", "status", "--porcelain"], cwd=root, text=True
                ).strip()
            ),
        }
    )
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    started = time.monotonic()
    result = calculate(Path.cwd(), started)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n"
    )
    print(
        json.dumps(
            {
                key: result[key]
                for key in (
                    "candidate_chips",
                    "signed_chips",
                    "difference_chips",
                    "street_components_chips",
                    "runtime_seconds",
                    "peak_rss_bytes",
                )
            },
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
