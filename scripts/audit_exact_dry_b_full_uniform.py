"""Independently recompute published dry-B full-policy values and attribution."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
import resource
import sys
import time
from pathlib import Path
from typing import Any

from poker_ai.postflop.tree import SpotTree

sys.path.insert(0, str(Path(__file__).resolve().parent))

from saved_policy_capability.evaluate import root_return  # noqa: E402
from saved_policy_capability.spot import (  # noqa: E402
    ARM,
    CONTROL_ARM,
    SavedSpotPolicy,
    _authenticated_tree,
    _read_policy,
)

CAP_SECONDS = 600.0
CAP_RSS_BYTES = 1_500_000_000
MASS_TOLERANCE = 1e-10
CHIP_TOLERANCE = 1e-9
EXPECTED_RAW_SHA256 = "ea1fb73ccdcdf4ee2b2815572806f961bea06f6a708708ce90980bf7381bb703"


def _guard(started: float) -> None:
    if time.monotonic() - started >= CAP_SECONDS:
        raise TimeoutError("fixed independent-audit wall cap reached")
    peak = int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    rss = peak * 1024 if platform.system() == "Linux" else peak
    if rss >= CAP_RSS_BYTES:
        raise MemoryError("fixed independent-audit RSS cap reached")


def _action_probabilities(
    tree: SpotTree, node: int, policy: SavedSpotPolicy
) -> tuple[float, ...]:
    state = tree.states[node]
    if state.chance:
        return state.chance_probabilities
    if state.actor == 0:
        # PR157 uniform chooses each supported legal action equally.
        return (1 / len(state.actions),) * len(state.actions)
    menu, probabilities = policy.rows[tree.keys[tree.information[node]]]
    if menu != state.actions or len(probabilities) != len(state.actions):
        raise ArithmeticError("published saved action menu changed")
    if (
        any(not math.isfinite(p) or p < 0 for p in probabilities)
        or abs(math.fsum(probabilities) - 1) > MASS_TOLERANCE
    ):
        raise ArithmeticError("published policy row no longer normalizes")
    return probabilities


def _forward(
    tree: SpotTree, policy: SavedSpotPolicy, started: float
) -> tuple[list[float], float, float]:
    reaches = [0.0] * len(tree.states)
    reaches[0] = 1.0
    for node, state in enumerate(tree.states):
        if node % 4096 == 0:
            _guard(started)
        if state.terminal:
            continue
        for child, probability in zip(
            tree.children[node], _action_probabilities(tree, node, policy), strict=True
        ):
            reaches[child] += reaches[node] * probability
    terminal = [
        (reaches[i], root_return(state))
        for i, state in enumerate(tree.states)
        if state.terminal
    ]
    mass = math.fsum(p for p, _ in terminal)
    if abs(mass - 1) > MASS_TOLERANCE:
        raise ArithmeticError("independent terminal mass does not normalize")
    return reaches, math.fsum(p * value for p, value in terminal), mass


def _backward_signed(
    tree: SpotTree, policy: SavedSpotPolicy, started: float
) -> list[float]:
    """Use engine seat-1 payout, separately from the source's seat-0 DP."""
    values = [0.0] * len(tree.states)
    for node in range(len(tree.states) - 1, -1, -1):
        if node % 4096 == 0:
            _guard(started)
        state = tree.states[node]
        if state.terminal:
            values[node] = root_return(state)
        else:
            values[node] = math.fsum(
                probability * values[child]
                for child, probability in zip(
                    tree.children[node],
                    _action_probabilities(tree, node, policy),
                    strict=True,
                )
            )
    return values


def audit(
    raw: dict[str, Any],
    tree: SpotTree,
    candidate: SavedSpotPolicy,
    signed: SavedSpotPolicy,
    started: float,
) -> dict[str, Any]:
    if (
        raw.get("schema") != "dry-b-full-uniform-v1"
        or raw.get("game") != tree.spot.name
    ):
        raise ArithmeticError("wrong raw schema/game")
    if (
        raw.get("candidate_policy_sha256") != candidate.policy_sha256
        or raw.get("signed_policy_sha256") != signed.policy_sha256
    ):
        raise ArithmeticError("raw policy identities changed")
    expected_infos = {i for i, owner in enumerate(tree.owners) if owner == 1}
    records = raw.get("rows")
    if not isinstance(records, list) or len(records) != len(expected_infos):
        raise ArithmeticError("missing or duplicate raw decision record")
    by_info = {row["info"]: row for row in records}
    if set(by_info) != expected_infos or len(by_info) != len(records):
        raise ArithmeticError("missing or duplicated raw information row")
    candidate_reach, candidate_root, candidate_mass = _forward(tree, candidate, started)
    _, signed_root, signed_mass = _forward(tree, signed, started)
    signed_values = _backward_signed(tree, signed, started)
    if abs(signed_values[0] - signed_root) > CHIP_TOLERANCE:
        raise ArithmeticError("independent signed backward and forward disagree")
    row_reach = {i: 0.0 for i in expected_infos}
    action_weight = {i: [0.0] * len(tree.menus[i]) for i in expected_infos}
    for node, state in enumerate(tree.states):
        if node % 4096 == 0:
            _guard(started)
        if state.terminal or state.chance or state.actor != 1:
            continue
        info = tree.information[node]
        row_reach[info] += candidate_reach[node]
        for action, child in enumerate(tree.children[node]):
            action_weight[info][action] += candidate_reach[node] * signed_values[child]
    components = []
    street: dict[str, list[float]] = {"turn": [], "river": []}
    for info in sorted(expected_infos):
        row = by_info[info]
        if (
            row["key"] != tree.keys[info]
            or abs(row["reach"] - row_reach[info]) > MASS_TOLERANCE
        ):
            raise ArithmeticError("raw key or reach changed")
        d_menu, d = candidate.rows[tree.keys[info]]
        s_menu, s = signed.rows[tree.keys[info]]
        if (
            d_menu != tree.menus[info]
            or s_menu != d_menu
            or list(d) != row["candidate_probabilities"]
            or list(s) != row["signed_probabilities"]
        ):
            raise ArithmeticError("raw saved probabilities changed")
        expected = math.fsum(
            (a - b) * value
            for a, b, value in zip(d, s, action_weight[info], strict=True)
        )
        if abs(expected - row["component_chips"]) > CHIP_TOLERANCE:
            raise ArithmeticError("raw decision component changed")
        conditional = (
            [value / row_reach[info] for value in action_weight[info]]
            if row_reach[info]
            else [None] * len(d)
        )
        for actual, saved in zip(
            conditional, row["conditional_action_values"], strict=True
        ):
            if (actual is None) != (saved is None) or (
                actual is not None and abs(actual - saved) > CHIP_TOLERANCE
            ):
                raise ArithmeticError("raw conditional action value changed")
        components.append(expected)
        street[row["street"]].append(expected)
    delta = candidate_root - signed_root
    if (
        max(
            abs(candidate_root - raw["candidate_chips"]),
            abs(signed_root - raw["signed_chips"]),
            abs(delta - raw["difference_chips"]),
            abs(math.fsum(components) - delta),
        )
        > CHIP_TOLERANCE
    ):
        raise ArithmeticError("independent root or additive identity changed")
    for label, values in street.items():
        if (
            abs(math.fsum(values) - raw["street_components_chips"][label])
            > CHIP_TOLERANCE
        ):
            raise ArithmeticError("raw street attribution changed")
    _guard(started)
    return {
        "status": "independent_full_tree_agrees",
        "candidate_chips": candidate_root,
        "signed_chips": signed_root,
        "difference_chips": delta,
        "component_sum_chips": math.fsum(components),
        "candidate_terminal_mass": candidate_mass,
        "signed_terminal_mass": signed_mass,
        "rows_checked": len(expected_infos),
        "tree_nodes": len(tree.states),
        "runtime_seconds": time.monotonic() - started,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    started = time.monotonic()
    root = Path.cwd()
    raw_bytes = (root / "results/dry-b-full-uniform/own/exact.json").read_bytes()
    if hashlib.sha256(raw_bytes).hexdigest() != EXPECTED_RAW_SHA256:
        raise ArithmeticError("published own raw SHA-256 mismatch")
    raw = json.loads(raw_bytes)
    spec, matrix = _authenticated_tree(root, "dry-b")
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
    result = audit(raw, matrix.source, candidate, signed, started)
    result["own_raw_sha256"] = EXPECTED_RAW_SHA256
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n"
    )
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
