"""Comparison-only OpenSpiel scalars and separate forward-return arithmetic."""

from __future__ import annotations

import json
import math
import os
import time
from pathlib import Path
from typing import Any

from public_allin_switch.evaluate import fixed_opponent_policy
from river_generalization.gate import require_archive
from river_generalization.native import installed_reference

from medium_fixed_opponent_transfer.gate import (
    NATIVE_ADMISSION,
    OWN,
    RETURNS,
    clean_head,
    require_own,
    source_fingerprint,
)
from medium_fixed_opponent_transfer.plan import (
    GAMES,
    LABELS,
    MAX_RSS,
    context,
    contract,
    paths,
)
from medium_fixed_opponent_transfer.returns import (
    STYLES,
    load_pair,
    peak_rss,
    save,
)
from poker_ai.postflop.controlled_checkpoints import pack_policy, read_snapshot
from poker_ai.postflop.learning_training import score_data
from poker_ai.postflop.range_reply import compare as own_compare
from poker_ai.postflop.tree import Policy, SpotTree
from poker_ai.solver_validation.matched_array_reference import ScalarReference, compare

PRIOR_CLOCK = Path("results/known-turn-collision-medium-transfer/native/job-state.json")


def independent_forward(tree: SpotTree, policy: Policy) -> float:
    """Accumulate terminal chips from explicit root-to-leaf edge products."""
    tree.validate_policy(policy)
    total = 0.0
    terminal_mass = 0.0
    queue = [(0, 1.0)]
    while queue:
        node, mass = queue.pop()
        state = tree.states[node]
        if state.terminal:
            if state.dealer is None or state.payoff != -state.dealer.net_payoffs[1]:
                raise ArithmeticError("terminal zero-sum ledger changed")
            total += mass * -state.payoff
            terminal_mass += mass
            continue
        edges = (
            tree.chance_probabilities[node]
            if state.chance
            else policy[tree.information[node]]
        )
        if len(edges) != len(tree.children[node]) or abs(math.fsum(edges) - 1) > 1e-10:
            raise ArithmeticError("illegal edge distribution")
        queue.extend(
            (child, mass * p)
            for child, p in zip(tree.children[node], edges, strict=True)
        )
    if abs(terminal_mass - 1) > 1e-10:
        raise ArithmeticError("forward terminal mass changed")
    return total


def forecast(root: Path, output: Path) -> None:
    """Use pinned 48-case native clock, plus fixed per-return allowance."""
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    require_own(root, fingerprint)
    require_archive(root, root / RETURNS, "returns_published", fingerprint)
    prior: dict[str, Any] = json.loads((root / PRIOR_CLOCK).read_bytes())
    if (
        prior["status"] != "passed"
        or prior["observed_wall_seconds"] != 383.04340299998876
    ):
        raise ArithmeticError("pinned reference-audit clock changed")
    scaled = math.ceil(prior["observed_wall_seconds"] * 8 / 48 * 1000) / 1000
    bound = 2 * (scaled + 24 * 10) + 120
    decision = dict(
        status="admitted" if bound < 900 else "rejected",
        strict_bound_seconds=bound,
        cap_seconds=900,
        prior_48_case_seconds=prior["observed_wall_seconds"],
        scaled_eight_case_seconds=scaled,
        forward_cases=24,
        forward_allowance_each_seconds=10,
        reserve_seconds=120,
        head=head,
        source_fingerprint=fingerprint,
    )
    output.mkdir(parents=True, exist_ok=False)
    save(output / "decision.json", decision)
    if decision["status"] != "admitted":
        raise ArithmeticError("strict native forecast rejected")


def audit(root: Path, output: Path) -> None:
    """Audit eight own final scalars and all 24 opponent roots separately."""
    contract(root)
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    require_own(root, fingerprint)
    require_archive(root, root / RETURNS, "returns_published", fingerprint)
    require_archive(root, root / NATIVE_ADMISSION, "admitted", fingerprint)
    decision = json.loads((root / NATIVE_ADMISSION / "decision.json").read_bytes())
    if decision["status"] != "admitted" or decision["strict_bound_seconds"] >= 900:
        raise ArithmeticError("published native admission changed")
    output.mkdir(parents=True, exist_ok=False)
    events = output / "events.jsonl"
    started = time.perf_counter()
    rows: list[dict[str, Any]] = []
    try:
        runtime = installed_reference()
        for game_index, game in enumerate(GAMES):
            scoring = context(root, game)
            refs = ScalarReference(scoring.exact), ScalarReference(scoring.partition)
            tree, d_policy, s_policy, _ = load_pair(root, game_index)
            published = json.loads((root / RETURNS / f"{game}.json").read_bytes())
            if published["game"] != game:
                raise ArithmeticError("published exact-return game changed")
            for arm_offset, bot in enumerate((s_policy, d_policy)):
                spec = paths()[2 * game_index + arm_offset]
                folder = root / OWN / "study" / f"path{spec.index:02d}"
                summary = json.loads((folder / "summary.json").read_bytes())
                readout = "linear_average" if arm_offset == 0 else "average"
                captures = [
                    row
                    for row in summary["captures"]
                    if row["metadata"]["work_label"] == LABELS[-1]
                    and row["metadata"]["readout"] == readout
                ]
                if len(captures) != 1:
                    raise ArithmeticError("final own scalar capture missing")
                saved = captures[0]
                policy = read_snapshot(
                    folder / saved["file"],
                    scoring.partition,
                    saved["receipt"],
                    saved["metadata"],
                )
                own = scoring.score(policy)
                if own_compare(score_data(scoring, own), saved["score"]) > 1e-9:
                    raise ArithmeticError("own score changed before reference")
                detail = dict(
                    policy=pack_policy(scoring.partition, policy),
                    metrics=own.metrics,
                    responses=own.responses,
                    replies=[
                        {
                            name: pack_policy(scoring.exact, reply)
                            for name, reply in group.items()
                        }
                        for group in own.replies
                    ],
                )
                native = compare(scoring, refs, detail)
                if native["maximum_error_chips"] >= 1e-9:
                    raise ArithmeticError("native exact exploitability failed")
                for style_index, style in enumerate(STYLES):
                    observed = independent_forward(
                        tree, fixed_opponent_policy(tree, bot, style)
                    )
                    expected = published["opponents"][style_index][
                        "signed_chips" if arm_offset == 0 else "candidate_chips"
                    ]
                    if abs(observed - expected) > 1e-9:
                        raise ArithmeticError("independent forward return mismatch")
                    row = dict(
                        game=game,
                        arm=spec.arm,
                        opponent=style,
                        forward_chips=observed,
                        published_chips=expected,
                        native_max_error_chips=native["maximum_error_chips"],
                    )
                    with events.open("a") as stream:
                        stream.write(json.dumps(row, sort_keys=True) + "\n")
                        stream.flush()
                        os.fsync(stream.fileno())
                    rows.append(row)
                if time.perf_counter() - started >= 780 or peak_rss() >= MAX_RSS:
                    raise ArithmeticError("native audit time or RSS cap reached")
        if len(rows) != 24:
            raise ArithmeticError("independent audit rows incomplete")
        save(
            output / "result.json",
            dict(
                status="completed",
                head=head,
                source_fingerprint=fingerprint,
                reference_runtime=runtime,
                seconds=time.perf_counter() - started,
                peak_rss_bytes=peak_rss(),
                rows=rows,
            ),
        )
    except BaseException as error:
        save(
            output / "failure.json",
            dict(
                status="failed_retained",
                rows=rows,
                failure=dict(type=type(error).__name__, reason=str(error)),
            ),
        )
        raise
