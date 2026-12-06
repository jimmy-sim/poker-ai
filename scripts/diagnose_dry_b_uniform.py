"""Read-only replay of every published dry-B/uniform paired hand; no new study."""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import resource
import subprocess
import sys
import time
from collections import defaultdict
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from poker_ai.cards import format_card
from poker_ai.postflop.game import Spot, SpotState

sys.path.insert(0, str(Path(__file__).resolve().parent))

from saved_policy_capability.admit import _published  # noqa: E402
from saved_policy_capability.evaluate import PairRecord, pair, root_return  # noqa: E402
from saved_policy_capability.report import summarize  # noqa: E402
from saved_policy_capability.spot import (  # noqa: E402
    SavedSpotPolicy,
    load_pr137_pair,
    observation_actions,
)

RAW = Path("results/saved-policy-multispot/evaluation/pairs.jsonl")
REPORT = Path("results/saved-policy-multispot/report/report.json")
RAW_SHA = "ce0b7b6fc8f1dae40e755bbca232f431777fa75a1e3da4505916306c667a9934"
REPORT_SHA = "9ecb5def804fe512adaf28519e8a57d663893c437acf56afd58bd143de277808"


def verified_bytes(value: bytes, expected: str) -> bytes:
    if hashlib.sha256(value).hexdigest() != expected:
        raise ArithmeticError("pinned input SHA-256 mismatch")
    return value


def world(spot: Spot, row: PairRecord) -> SpotState:
    state = SpotState(spot)
    for action in (row["first"], row["second"], *row["future"]):
        if not state.chance:
            raise ArithmeticError("extra chance action")
        state = state.child(action)
    if state.chance or state.terminal:
        raise ArithmeticError("incomplete decision world")
    return state


def replay(initial: SpotState, actions: Sequence[int], expected: int) -> SpotState:
    state = initial
    for code in actions:
        if state.terminal or type(code) is not int or code not in state.actions:
            raise ArithmeticError("illegal or extra saved action")
        state = state.child(code)
    if not state.terminal or root_return(state) != expected:
        raise ArithmeticError("saved path is truncated or return differs")
    return state


def divergence(
    initial: SpotState,
    candidate: SavedSpotPolicy,
    control: SavedSpotPolicy,
    first: Sequence[int],
    second: Sequence[int],
) -> dict[str, Any] | None:
    state = initial
    for index, (left, right) in enumerate(zip(first, second, strict=False)):
        if left == right:
            state = state.child(left)
            continue
        dealer = state.dealer
        if dealer is None or state.actor != 1:
            raise ArithmeticError("first divergence must be the saved-policy seat")
        observation = dealer.observe(1)
        actions, candidate_probs = candidate.rows[state.information]
        control_actions, control_probs = control.rows[state.information]
        if actions != control_actions or actions != state.actions:
            raise ArithmeticError("divergent probability menu mismatch")
        return {
            "index": index,
            "actor": state.actor,
            "street": dealer.street.name,
            "board": [format_card(c) for c in observation.board],
            "policy_hole": [format_card(c) for c in observation.hole_cards],
            "pot_chips": dealer.pot,
            "legal_codes": list(actions),
            "legal_actions": [
                f"{a.kind.value} {a.amount}" if a.amount is not None else a.kind.value
                for _, a in observation_actions(
                    observation, state.spot.rules.action_abstraction
                )
            ],
            "candidate_code": left,
            "control_code": right,
            "candidate_probabilities": list(candidate_probs),
            "control_probabilities": list(control_probs),
            "prefix_codes": list(first[:index]),
        }
    if list(first) != list(second):
        raise ArithmeticError("one saved path improperly prefixes the other")
    return None


def audit_pair(
    row: PairRecord, candidate: SavedSpotPolicy, control: SavedSpotPolicy
) -> dict[str, Any]:
    initial = world(candidate.spot, row)
    replay(initial, row["candidate_actions"], row["candidate_chips"])
    replay(initial, row["control_actions"], row["control_chips"])
    regenerated = pair(
        "dry-b", "uniform", row["block_seed"], row["deal_index"], candidate, control
    )
    if regenerated != row:
        raise ArithmeticError("original seeded pair does not reproduce archived row")
    return {
        **row,
        "first_divergence": divergence(
            initial,
            candidate,
            control,
            row["candidate_actions"],
            row["control_actions"],
        ),
    }


def totals(rows: Sequence[dict[str, Any]]) -> dict[str, int | float]:
    differences = [row["difference_chips"] for row in rows]
    return {
        "pairs": len(rows),
        "candidate_chips": sum(row["candidate_chips"] for row in rows),
        "control_chips": sum(row["control_chips"] for row in rows),
        "difference_chips": sum(differences),
        "mean_difference_pots": sum(differences) / (36 * len(rows)) if rows else 0.0,
        "positive_chips": sum(v for v in differences if v > 0),
        "negative_chips": sum(v for v in differences if v < 0),
        "better": sum(v > 0 for v in differences),
        "equal": sum(v == 0 for v in differences),
        "worse": sum(v < 0 for v in differences),
    }


def diagnose(root: Path) -> dict[str, Any]:
    started = time.monotonic()
    raw = verified_bytes(_published(root, RAW), RAW_SHA)
    published = json.loads(verified_bytes(_published(root, REPORT), REPORT_SHA))
    rows = [json.loads(line) for line in raw.splitlines()]
    recomputed = summarize(rows)
    for key, value in recomputed.items():
        if published.get(key) != json.loads(json.dumps(value)):
            raise ArithmeticError(f"published report mismatch: {key}")
    selected = [r for r in rows if r["spot"] == "dry-b" and r["style"] == "uniform"]
    if len(selected) != 512:
        raise ArithmeticError("full 512-pair cell required")
    candidate, control = load_pr137_pair(root, "dry-b")
    audited: list[dict[str, Any]] = []
    for row in selected:
        rss = int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
        rss *= 1024 if platform.system() != "Darwin" else 1
        if time.monotonic() - started >= 180 or rss >= 1_500_000_000:
            raise TimeoutError("diagnostic time/memory cap reached")
        audited.append(audit_pair(row, candidate, control))
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    blocks: dict[str, list[dict[str, Any]]] = defaultdict(list)
    holes: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in audited:
        d = row["first_divergence"]
        key = (
            f"{d['street']} {d['candidate_code']} vs {d['control_code']}"
            if d
            else "identical path"
        )
        groups[key].append(row)
        blocks[str(row["block_seed"])].append(row)
        hole = " ".join(
            format_card(c) for c in candidate.spot.ranges[1][row["second"]].cards
        )
        holes[hole].append(row)
    ordered = sorted(
        audited, key=lambda r: (r["difference_chips"], r["block_seed"], r["deal_index"])
    )
    return {
        "status": "all512savedpaths_and_seeded_pairs_reconciled",
        "raw_sha256": RAW_SHA,
        "report_sha256": REPORT_SHA,
        "all_grid_pairs": len(rows),
        "totals": totals(audited),
        "first_divergence_groups": {k: totals(v) for k, v in sorted(groups.items())},
        "blocks": {k: totals(v) for k, v in sorted(blocks.items())},
        "policy_hands": {k: totals(v) for k, v in sorted(holes.items())},
        "largest_losses": [r for r in ordered if r["difference_chips"] < 0][:5],
        "largest_gains": sorted(
            [r for r in audited if r["difference_chips"] > 0],
            key=lambda r: (-r["difference_chips"], r["block_seed"], r["deal_index"]),
        )[:5],
        "audited_pairs": audited,
        "candidate_sha256": candidate.policy_sha256,
        "control_sha256": control.policy_sha256,
        "metadata": {
            "head": subprocess.check_output(
                ["git", "rev-parse", "HEAD"], cwd=root, text=True
            ).strip(),
            "source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "python": platform.python_version(),
            "whole_seconds": time.monotonic() - started,
            "peak_rss_native_units": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            "platform": platform.platform(),
            "training": False,
            "new_evaluation": False,
        },
        "limitation": (
            "Observed path differences are descriptive, not causal action "
            "values or a new population-strength estimate."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result = diagnose(Path(__file__).resolve().parents[1])
    with args.output.open("x") as handle:
        json.dump(result, handle, indent=2, sort_keys=True)
        handle.write("\n")
    print(json.dumps({"status": result["status"], "totals": result["totals"]}))


if __name__ == "__main__":
    main()
