"""Per-arm independent return and comparison-only scalar audit."""

from __future__ import annotations

import json
import math
import os
import resource
import sys
import time
from pathlib import Path
from typing import Any

from public_allin_switch.evaluate import checked_game, fixed_opponent_policy
from river_generalization.native import installed_reference
from river_strength.representation import build_river_candidate
from turn_exact_transfer.representation import exact_turn_candidate

from medium_fixed_audit_recovery.gate import require_admission
from medium_fixed_audit_recovery.plan import (
    ARM_CAP_SECONDS,
    ARMS,
    GAMES,
    INPUT,
    POT_CHIPS,
    RSS_CAP_BYTES,
    STYLES,
    TOLERANCE_CHIPS,
    WORK,
)
from poker_ai.abstraction.model import CardAbstraction
from poker_ai.finite import FloatArray
from poker_ai.postflop.controlled_checkpoints import pack_policy, read_snapshot
from poker_ai.postflop.controlled_scoring import ScoringContext
from poker_ai.postflop.game import load_spot
from poker_ai.postflop.learning_training import score_data
from poker_ai.postflop.matrix import MatrixTree, recall_violations
from poker_ai.postflop.range_reply import compare as own_compare
from poker_ai.postflop.river_distinctions import river_mask
from poker_ai.postflop.tree import Policy, SpotTree
from poker_ai.solver_validation.matched_array_reference import ScalarReference, compare


def peak_rss_bytes() -> int:
    """Process peak resident bytes under macOS/Linux resource conventions."""
    value = int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    return value if sys.platform == "darwin" else 1024 * value


def independent_forward(tree: SpotTree, policy: Policy) -> float:
    """Sum seat-1 terminal chips using explicit root-to-leaf edge products.

    Node `payoff` is seat-0 net chips; seat-1 return is its negative. Chance
    weights already include the original conditioned joint range and legal river.
    The explicit forward ledger is independent of `SpotTree.values`' backward
    calculation. Mass and zero-sum checks use the original 1e-10 tolerance.
    """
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
        if (
            len(edges) != len(tree.children[node])
            or abs(math.fsum(edges) - 1) > 1e-10
            or any(not math.isfinite(p) or p < 0 or p > 1 for p in edges)
        ):
            raise ArithmeticError("illegal edge distribution")
        queue.extend(
            (child, mass * probability)
            for child, probability in zip(tree.children[node], edges, strict=True)
        )
    if abs(terminal_mass - 1) > 1e-10:
        raise ArithmeticError("forward terminal mass changed")
    return total


def context(root: Path, game: str) -> ScoringContext:
    """Rebuild the unchanged PR #171 exact-turn representation and source game."""
    if game not in GAMES:
        raise ValueError("outside fixed four-game cohort")
    path = root / INPUT / f"configs/medium-fixed-opponent-transfer-spots/{game}.json"
    source = SpotTree.build(load_spot(path))
    checked_game(source)
    model = CardAbstraction.load(root / "results/card-models/potential-8.json")
    q8 = build_river_candidate(source, model)
    exact = exact_turn_candidate(source, q8)
    if (
        exact.source is not source
        or recall_violations(exact)
        or len(exact.player) > 200_000
        or not len(exact.keys)
    ):
        raise ArithmeticError("frozen exact-turn representation invalid")
    masks = river_mask(exact, 0), river_mask(exact, 1)
    return ScoringContext(exact, exact, exact.exact_to_abstract, masks)


def load_arm(
    root: Path, index: int, scoring: ScoringContext
) -> tuple[FloatArray, Policy, dict[str, Any]]:
    """Authenticate one saved final average and expand it to exact source rows."""
    if not 0 <= index < 8:
        raise ValueError("outside fixed eight-arm cohort")
    matrix = scoring.partition
    if not isinstance(matrix, MatrixTree):
        raise ArithmeticError("exact-turn matrix required")
    folder = (
        root
        / INPUT
        / f"results/medium-fixed-opponent-transfer/own/study/path{index:02d}"
    )
    summary: dict[str, Any] = json.loads((folder / "summary.json").read_bytes())
    expected = {
        "index": index,
        "game": GAMES[index // 2],
        "arm": ARMS[index % 2],
        "seed": 0,
    }
    if (
        summary["path"] != expected
        or summary["labels"] != [40_000_000, 80_000_000]
        or summary["final_work"] != WORK
        or len(summary["captures"]) != 4
    ):
        raise ArithmeticError("saved path identity or work changed")
    readout = "linear_average" if index % 2 == 0 else "average"
    captures = [
        row
        for row in summary["captures"]
        if row["metadata"]["work_label"] == 80_000_000
        and row["metadata"]["readout"] == readout
    ]
    if len(captures) != 1:
        raise ArithmeticError("one final average capture required")
    saved = captures[0]
    if (
        saved["metadata"]["binding"] != summary["binding"]
        or saved["metadata"]["total_work"] != WORK
    ):
        raise ArithmeticError("snapshot binding changed")
    policy = read_snapshot(
        folder / saved["file"], matrix, saved["receipt"], saved["metadata"]
    )
    exact = matrix.exact_policy(policy)
    matrix.source.validate_policy(exact)
    return policy, exact, saved


def write_once(path: Path, value: dict[str, Any]) -> None:
    """Create one durable checked row without overwriting a prior attempt."""
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    with path.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def audit_arm(root: Path, index: int, output: Path) -> None:
    """One fresh-process arm, original policy, three returns and one scalar."""
    fingerprint = require_admission(root)
    if not 0 <= index < 8:
        raise ValueError("outside fixed eight-arm cohort")
    output.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    rows: list[dict[str, Any]] = []
    try:
        game = GAMES[index // 2]
        scoring = context(root, game)
        matrix = scoring.partition
        if not isinstance(matrix, MatrixTree):
            raise ArithmeticError("exact-turn matrix required")
        tree = matrix.source
        abstract_policy, bot, saved = load_arm(root, index, scoring)
        own = scoring.score(abstract_policy)
        if own_compare(score_data(scoring, own), saved["score"]) > TOLERANCE_CHIPS:
            raise ArithmeticError("published own score changed before reference")
        runtime = installed_reference()
        refs = ScalarReference(scoring.exact), ScalarReference(scoring.partition)
        detail = {
            "policy": pack_policy(scoring.partition, abstract_policy),
            "metrics": own.metrics,
            "responses": own.responses,
            "replies": [
                {
                    name: pack_policy(scoring.exact, reply)
                    for name, reply in group.items()
                }
                for group in own.replies
            ],
        }
        native = compare(scoring, refs, detail)
        if native["maximum_error_chips"] >= TOLERANCE_CHIPS:
            raise ArithmeticError("native exact exploitability mismatch")
        published: dict[str, Any] = json.loads(
            (
                root
                / INPUT
                / f"results/medium-fixed-opponent-transfer/returns/{game}.json"
            ).read_bytes()
        )
        if published["game"] != game:
            raise ArithmeticError("published return game changed")
        for style_index, style in enumerate(STYLES):
            observed = independent_forward(
                tree, fixed_opponent_policy(tree, bot, style)
            )
            expected = published["opponents"][style_index][
                "signed_chips" if index % 2 == 0 else "candidate_chips"
            ]
            if abs(observed - expected) > TOLERANCE_CHIPS:
                raise ArithmeticError("independent forward return mismatch")
            rows.append(
                {
                    "game": game,
                    "index": index,
                    "arm": ARMS[index % 2],
                    "opponent": style,
                    "forward_chips": observed,
                    "published_chips": expected,
                    "native_max_error_chips": native["maximum_error_chips"],
                }
            )
            write_once(output / f"{style}.json", rows[-1])
            if (
                time.perf_counter() - started >= ARM_CAP_SECONDS
                or peak_rss_bytes() >= RSS_CAP_BYTES
            ):
                raise ArithmeticError("per-arm time or RSS cap reached")
        write_once(
            output / "result.json",
            {
                "status": "completed",
                "index": index,
                "game": game,
                "arm": ARMS[index % 2],
                "source_fingerprint": fingerprint,
                "runtime": runtime,
                "seconds": time.perf_counter() - started,
                "peak_rss_bytes": peak_rss_bytes(),
                "initial_pot_chips": POT_CHIPS,
                "rows": rows,
            },
        )
    except BaseException as error:
        write_once(
            output / "failure.json",
            {
                "status": "failed_retained",
                "index": index,
                "rows": rows,
                "seconds": time.perf_counter() - started,
                "peak_rss_bytes": peak_rss_bytes(),
                "failure": {"type": type(error).__name__, "reason": str(error)},
            },
        )
        raise
