"""Independent forward/backward audit of published passive/pressure exact returns."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
import resource
import signal
import sys
import time
from pathlib import Path
from typing import Any

from poker_ai.engine import ActionKind
from poker_ai.postflop.tree import SpotTree

sys.path.insert(0, str(Path(__file__).resolve().parent))

from saved_policy_capability.evaluate import root_return  # noqa: E402
from saved_policy_capability.spot import (  # noqa: E402
    ARM,
    CONTROL_ARM,
    SavedSpotPolicy,
    _authenticated_tree,
    _read_policy,
    observation_actions,
)

CAP_SECONDS = 600.0
CAP_RSS_BYTES = 1_500_000_000
MASS_TOLERANCE = 1e-10
CHIP_TOLERANCE = 1e-9
STYLES = ("passive", "pressure")


def guard(started: float) -> None:
    peak = int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    rss = peak * 1024 if platform.system() == "Linux" else peak
    if time.monotonic() - started >= CAP_SECONDS:
        raise TimeoutError("fixed independent-audit deadline reached")
    if rss >= CAP_RSS_BYTES:
        raise MemoryError("fixed independent-audit RSS cap reached")


def action_probabilities(
    tree: SpotTree, node: int, policy: SavedSpotPolicy, style: str
) -> tuple[float, ...]:
    """Build action probabilities directly from saved rows and acting observation."""
    state = tree.states[node]
    if state.chance:
        return state.chance_probabilities
    if state.actor == 0:
        if state.dealer is None:
            raise ArithmeticError("opponent node has no dealer")
        observed = state.dealer.observe(0)
        concrete = observation_actions(observed, tree.spot.rules.action_abstraction)
        if tuple(code for code, _ in concrete) != state.actions:
            raise ArithmeticError("independent opponent menu changed")
        if style == "pressure":
            raises = [
                (index, action.amount or 0)
                for index, (_, action) in enumerate(concrete)
                if action.kind == ActionKind.RAISE_TO
            ]
            if raises:
                choice = max(raises, key=lambda item: item[1])[0]
                return tuple(float(i == choice) for i in range(len(concrete)))
        if style not in STYLES:
            raise ValueError("unexpected opponent style")
        for choice, (_, action) in enumerate(concrete):
            if action.kind in (ActionKind.CHECK, ActionKind.CALL):
                return tuple(float(i == choice) for i in range(len(concrete)))
        raise ArithmeticError("independent opponent has no check/call")
    menu, probabilities = policy.rows[tree.keys[tree.information[node]]]
    if menu != state.actions or len(probabilities) != len(menu):
        raise ArithmeticError("independent saved menu changed")
    if any(not math.isfinite(p) or p < 0 for p in probabilities):
        raise ArithmeticError("invalid saved probability")
    if abs(math.fsum(probabilities) - 1) > MASS_TOLERANCE:
        raise ArithmeticError("saved probability mass changed")
    return probabilities


def forward(
    tree: SpotTree, policy: SavedSpotPolicy, style: str, started: float
) -> tuple[list[float], float]:
    reach = [0.0] * len(tree.states)
    reach[0] = 1.0
    for node, state in enumerate(tree.states):
        if node % 4096 == 0:
            guard(started)
        if state.terminal:
            continue
        probabilities = action_probabilities(tree, node, policy, style)
        for child, p in zip(tree.children[node], probabilities, strict=True):
            reach[child] += reach[node] * p
    terminals = [
        (reach[node], root_return(state))
        for node, state in enumerate(tree.states)
        if state.terminal
    ]
    if abs(math.fsum(p for p, _ in terminals) - 1) > MASS_TOLERANCE:
        raise ArithmeticError("independent terminal mass differs from one")
    return reach, math.fsum(p * payoff for p, payoff in terminals)


def signed_continuation(
    tree: SpotTree, policy: SavedSpotPolicy, style: str, started: float
) -> list[float]:
    values = [0.0] * len(tree.states)
    for node in range(len(tree.states) - 1, -1, -1):
        if node % 4096 == 0:
            guard(started)
        state = tree.states[node]
        if state.terminal:
            values[node] = root_return(state)
        else:
            values[node] = math.fsum(
                p * values[child]
                for child, p in zip(
                    tree.children[node],
                    action_probabilities(tree, node, policy, style),
                    strict=True,
                )
            )
    return values


def audit(
    raw: dict[str, Any],
    tree: SpotTree,
    candidate: SavedSpotPolicy,
    signed: SavedSpotPolicy,
    style: str,
    started: float,
) -> dict[str, Any]:
    if raw.get("schema") != "dry-b-other-opponents-v1" or raw.get("opponent") != style:
        raise ArithmeticError("wrong raw schema or opponent")
    if raw.get("game") != tree.spot.name:
        raise ArithmeticError("wrong raw game")
    if (
        raw.get("candidate_policy_sha256") != candidate.policy_sha256
        or raw.get("signed_policy_sha256") != signed.policy_sha256
    ):
        raise ArithmeticError("wrong raw checkpoint hashes")
    expected = {i for i, owner in enumerate(tree.owners) if owner == 1}
    records = raw.get("rows")
    if not isinstance(records, list) or len(records) != len(expected):
        raise ArithmeticError("missing or extra raw bot record")
    by_info = {row["info"]: row for row in records}
    if len(by_info) != len(records) or set(by_info) != expected:
        raise ArithmeticError("duplicate or wrong raw bot row")
    candidate_reach, candidate_root = forward(tree, candidate, style, started)
    _, signed_root = forward(tree, signed, style, started)
    signed_values = signed_continuation(tree, signed, style, started)
    if abs(signed_values[0] - signed_root) > CHIP_TOLERANCE:
        raise ArithmeticError("independent forward/backward root mismatch")
    reach_by_info = {i: 0.0 for i in expected}
    action_weight = {i: [0.0] * len(tree.menus[i]) for i in expected}
    for node, state in enumerate(tree.states):
        if node % 4096 == 0:
            guard(started)
        if state.terminal or state.chance or state.actor != 1:
            continue
        info = tree.information[node]
        reach_by_info[info] += candidate_reach[node]
        for index, child in enumerate(tree.children[node]):
            action_weight[info][index] += candidate_reach[node] * signed_values[child]
    components: list[float] = []
    street: dict[str, list[float]] = {"turn": [], "river": []}
    for info in sorted(expected):
        row = by_info[info]
        if (
            row["key"] != tree.keys[info]
            or abs(row["reach"] - reach_by_info[info]) > MASS_TOLERANCE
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
            raise ArithmeticError("raw action order/probabilities changed")
        component = math.fsum(
            (dp - sp) * value
            for dp, sp, value in zip(d, s, action_weight[info], strict=True)
        )
        if abs(component - row["component_chips"]) > CHIP_TOLERANCE:
            raise ArithmeticError("raw decision component changed")
        conditional = (
            [value / reach_by_info[info] for value in action_weight[info]]
            if reach_by_info[info]
            else [None] * len(d)
        )
        for actual, saved in zip(
            conditional, row["conditional_action_values"], strict=True
        ):
            if (actual is None) != (saved is None) or (
                actual is not None and abs(actual - saved) > CHIP_TOLERANCE
            ):
                raise ArithmeticError("raw conditional action value changed")
        components.append(component)
        street[row["street"]].append(component)
    difference = candidate_root - signed_root
    if (
        max(
            abs(candidate_root - raw["candidate_chips"]),
            abs(signed_root - raw["signed_chips"]),
            abs(difference - raw["difference_chips"]),
            abs(math.fsum(components) - difference),
        )
        > CHIP_TOLERANCE
    ):
        raise ArithmeticError("independent root/additive reconciliation failed")
    for name, values in street.items():
        if (
            abs(math.fsum(values) - raw["street_components_chips"][name])
            > CHIP_TOLERANCE
        ):
            raise ArithmeticError("independent street attribution changed")
    return {
        "opponent": style,
        "candidate_chips": candidate_root,
        "signed_chips": signed_root,
        "difference_chips": difference,
        "component_sum_chips": math.fsum(components),
        "turn_component_chips": math.fsum(street["turn"]),
        "river_component_chips": math.fsum(street["river"]),
        "rows_checked": len(expected),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--own", required=True, type=Path)
    parser.add_argument("--sha-passive", required=True)
    parser.add_argument("--sha-pressure", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    signal.signal(
        signal.SIGALRM,
        lambda *_: (_ for _ in ()).throw(TimeoutError("600-second audit cap")),
    )
    signal.setitimer(signal.ITIMER_REAL, CAP_SECONDS)
    started = time.monotonic()
    spec, matrix = _authenticated_tree(Path.cwd(), "dry-b")
    candidate = _read_policy(
        Path.cwd(),
        matrix,
        spec,
        spec.candidate_index,
        ARM,
        "average",
        spec.candidate_sha256,
    )
    signed = _read_policy(
        Path.cwd(),
        matrix,
        spec,
        spec.control_index,
        CONTROL_ARM,
        "linear_average",
        spec.control_sha256,
    )
    output: dict[str, Any] = {}
    for style, sha in zip(STYLES, (args.sha_passive, args.sha_pressure), strict=True):
        raw_bytes = (args.own / f"{style}.json").read_bytes()
        if hashlib.sha256(raw_bytes).hexdigest() != sha:
            raise ArithmeticError(f"{style} own archive SHA-256 mismatch")
        raw = json.loads(raw_bytes)
        output[style] = audit(raw, matrix.source, candidate, signed, style, started)
        output[style]["own_sha256"] = sha
        guard(started)
    output["runtime_seconds"] = time.monotonic() - started
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(output, indent=2, sort_keys=True, allow_nan=False) + "\n"
    )
    signal.setitimer(signal.ITIMER_REAL, 0)
    print(json.dumps(output, sort_keys=True))


if __name__ == "__main__":
    main()
