"""Exact saved dry-B policy returns against PR157 passive and pressure opponents.

Values are seat-1 chips per original weighted deal; no sampling is used.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
import signal
import subprocess
import sys
import time
from pathlib import Path
from typing import Literal

from poker_ai.engine import ActionKind
from poker_ai.postflop.tree import Policy, SpotTree

sys.path.insert(0, str(Path(__file__).resolve().parent))

from exact_dry_b_full_uniform import (  # noqa: E402
    CAP_RSS_BYTES,
    CAP_SECONDS,
    CHIP_TOLERANCE,
    MASS_TOLERANCE,
    decompose,
    guard,
    rss_bytes,
)
from saved_policy_capability.evaluate import root_return  # noqa: E402
from saved_policy_capability.spot import (  # noqa: E402
    ARM,
    CONTROL_ARM,
    SPOTS,
    _authenticated_tree,
    _read_policy,
    observation_actions,
)

Style = Literal["passive", "pressure"]
STYLES: tuple[Style, ...] = ("passive", "pressure")


def opponent_distribution(tree: SpotTree, info: int, style: Style) -> tuple[float, ...]:
    """Replay PR157's observation-only deterministic action rule."""
    if tree.owners[info] != 0:
        raise ArithmeticError("opponent distribution requested for bot row")
    state = tree.states[tree.representatives[info]]
    if state.dealer is None:
        raise ArithmeticError("opponent decision has no dealer")
    observed = state.dealer.observe(0)
    concrete = observation_actions(observed, tree.spot.rules.action_abstraction)
    if tuple(code for code, _ in concrete) != tree.menus[info]:
        raise ArithmeticError("opponent observation and tree menus differ")
    if style == "pressure":
        raises = [
            (index, action.amount or 0)
            for index, (_, action) in enumerate(concrete)
            if action.kind == ActionKind.RAISE_TO
        ]
        if raises:
            chosen = max(raises, key=lambda item: item[1])[0]
            return tuple(float(index == chosen) for index in range(len(concrete)))
    if style not in STYLES:
        raise ValueError(f"unknown frozen opponent: {style}")
    for chosen, (_, action) in enumerate(concrete):
        if action.kind in (ActionKind.CHECK, ActionKind.CALL):
            return tuple(float(index == chosen) for index in range(len(concrete)))
    raise ArithmeticError("opponent has no supported check/call")


def full_policy(
    tree: SpotTree,
    rows: dict[str, tuple[tuple[int, ...], tuple[float, ...]]],
    style: Style,
) -> Policy:
    """Authenticate every saved bot row and every opponent legal menu."""
    if set(rows) != set(tree.keys):
        raise ArithmeticError("missing, extra or duplicate saved observation row")
    policy: list[tuple[float, ...]] = []
    for info, (key, menu, owner) in enumerate(
        zip(tree.keys, tree.menus, tree.owners, strict=True)
    ):
        state = tree.states[tree.representatives[info]]
        if state.dealer is None:
            raise ArithmeticError("decision has no dealer")
        observed = state.dealer.observe(owner)
        concrete = observation_actions(observed, tree.spot.rules.action_abstraction)
        if tuple(code for code, _ in concrete) != menu:
            raise ArithmeticError("observed supported legal menu changed")
        if owner == 0:
            policy.append(opponent_distribution(tree, info, style))
        else:
            saved_menu, probabilities = rows[key]
            if saved_menu != menu:
                raise ArithmeticError("saved action ordering changed")
            policy.append(probabilities)
    result = tuple(policy)
    tree.validate_policy(result)
    return result


def check_game(tree: SpotTree) -> None:
    """Reject altered joint/card/river structure and terminal accounting."""
    spot = tree.spot
    if spot.name != "collision_medium_dry_oop_b" or spot.board != SPOTS["dry-b"].board:
        raise ArithmeticError("original dry-B game identity changed")
    if abs(math.fsum(p for _, _, p in spot.joint) - 1) > MASS_TOLERANCE:
        raise ArithmeticError("weighted joint range does not normalize")
    if spot.worlds != 44 * len(spot.joint):
        raise ArithmeticError("legal river enumeration changed")
    for first, second, _ in spot.joint:
        cards = spot.board + spot.ranges[0][first].cards + spot.ranges[1][second].cards
        if len(set(cards)) != 8:
            raise ArithmeticError("joint range contains blocked cards")
    for state in tree.states:
        if (
            state.chance
            and abs(math.fsum(state.chance_probabilities) - 1) > MASS_TOLERANCE
        ):
            raise ArithmeticError("chance row does not normalize")
        if state.terminal and (
            int(state.payoff) != state.payoff
            or state.dealer is None
            or root_return(state) != -state.payoff
        ):
            raise ArithmeticError("terminal payout or zero-sum conservation changed")


def calculate(root: Path, output: Path, started: float) -> None:
    """Write one checked raw file per opponent; preserve a valid partial first file."""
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
    tree = matrix.source
    if candidate_saved.spot != tree.spot or signed_saved.spot != tree.spot:
        raise ArithmeticError("authenticated saved game differs")
    check_game(tree)
    guard(started)
    for style in STYLES:
        target = output / f"{style}.json"
        if target.exists():
            raise FileExistsError(target)
        candidate = full_policy(tree, dict(candidate_saved.rows), style)
        signed = full_policy(tree, dict(signed_saved.rows), style)
        result = decompose(tree, candidate, signed, require_pr161=False)
        guard(started)
        if (
            abs(result["component_sum_chips"] - result["difference_chips"])
            > CHIP_TOLERANCE
        ):
            raise ArithmeticError("attribution mismatch")
        result.update(
            {
                "schema": "dry-b-other-opponents-v1",
                "opponent": style,
                "game": tree.spot.name,
                "candidate_policy_sha256": candidate_saved.policy_sha256,
                "signed_policy_sha256": signed_saved.policy_sha256,
                "joint_pairs": len(tree.spot.joint),
                "river_worlds": tree.spot.worlds,
                "tree_nodes": len(tree.states),
                "information_rows": len(tree.keys),
                "runtime_seconds_cumulative": time.monotonic() - started,
                "peak_rss_bytes": rss_bytes(),
                "python": sys.version.split()[0],
                "platform": platform.platform(),
                "lock_sha256": hashlib.sha256(
                    (root / "uv.lock").read_bytes()
                ).hexdigest(),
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
        output.mkdir(parents=True, exist_ok=True)
        target.write_text(
            json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n"
        )
        print(
            json.dumps(
                {
                    "opponent": style,
                    "candidate_chips": result["candidate_chips"],
                    "signed_chips": result["signed_chips"],
                    "difference_chips": result["difference_chips"],
                    "runtime_seconds_cumulative": result["runtime_seconds_cumulative"],
                    "peak_rss_bytes": result["peak_rss_bytes"],
                },
                sort_keys=True,
            ),
            flush=True,
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if any((args.output / f"{style}.json").exists() for style in STYLES):
        raise FileExistsError("one or more opponent outcome files already exist")
    signal.signal(
        signal.SIGALRM, lambda *_: (_ for _ in ()).throw(TimeoutError("600-second cap"))
    )
    signal.setitimer(signal.ITIMER_REAL, CAP_SECONDS)
    started = time.monotonic()
    try:
        calculate(Path.cwd(), args.output, started)
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
    if rss_bytes() >= CAP_RSS_BYTES:
        raise MemoryError("fixed peak RSS cap reached")


if __name__ == "__main__":
    main()
