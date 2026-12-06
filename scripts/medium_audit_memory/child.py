"""One cold process per authenticated medium game/arm; no policy crosses IPC."""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any

from medium_fixed_opponent_transfer.gate import OWN, RETURNS
from medium_fixed_opponent_transfer.plan import context
from medium_fixed_opponent_transfer.returns import peak_rss, saved_average
from public_allin_switch.evaluate import checked_game, fixed_opponent_policy
from river_generalization.gate import require_archive
from river_generalization.native import installed_reference

from medium_audit_memory.gate import (
    SOURCE,
    contract,
    require_admission,
    require_stage,
    source_fingerprint,
)
from medium_audit_memory.ledger import forward_return
from poker_ai.postflop.controlled_checkpoints import pack_policy, read_snapshot
from poker_ai.postflop.learning_training import score_data
from poker_ai.postflop.matrix import MatrixTree
from poker_ai.postflop.range_reply import compare as own_compare
from poker_ai.solver_validation.matched_array_reference import ScalarReference, compare


def append_event(path: Path | None, row: dict[str, Any]) -> None:
    """Persist each completed case step before attempting the next calculation."""
    if path is None:
        return
    with path.open("a") as stream:
        stream.write(json.dumps(row, sort_keys=True, allow_nan=False) + "\n")
        stream.flush()
        os.fsync(stream.fileno())


def one_case(
    root: Path,
    game_index: int,
    arm_offset: int,
    *,
    score_blind: bool,
    events: Path | None = None,
) -> dict[str, Any]:
    """Load exactly one saved policy; audit only after published source/admission."""
    settings = contract(root)
    fingerprint = source_fingerprint(root)
    require_stage(root, SOURCE, "source_qualified", fingerprint)
    require_archive(root, root / OWN, "own_published", settings["source_fingerprint"])
    require_archive(
        root, root / RETURNS, "returns_published", settings["source_fingerprint"]
    )
    if not score_blind:
        require_admission(root, fingerprint)
    game = settings["games"][game_index]
    arm = settings["arms"][arm_offset]
    started = time.perf_counter()
    cpu_started = time.process_time()
    scoring = context(root, game)
    matrix = scoring.partition
    if not isinstance(matrix, MatrixTree):
        raise ArithmeticError("expected exact-turn saved-policy game")
    bot, saved = saved_average(root, game_index, arm_offset, matrix)
    tree = matrix.source
    checked_game(tree)
    tree.validate_policy(bot)
    row: dict[str, Any] = dict(
        game=game,
        arm=arm,
        policy_receipt=saved["receipt"],
        source_fingerprint=fingerprint,
        tree_nodes=len(tree.states),
        score_blind=score_blind,
    )
    append_event(events, dict(stage="loaded", **row))
    if not score_blind:
        runtime = installed_reference()
        folder = root / OWN / "study" / f"path{2 * game_index + arm_offset:02d}"
        abstract = read_snapshot(
            folder / saved["file"], matrix, saved["receipt"], saved["metadata"]
        )
        own = scoring.score(abstract)
        if (
            own_compare(score_data(scoring, own), saved["score"])
            > settings["absolute_error_tolerance_chips_strict"]
        ):
            raise ArithmeticError(
                "published own score differs from authenticated snapshot"
            )
        detail = dict(
            policy=pack_policy(matrix, abstract),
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
        native = compare(
            scoring,
            (ScalarReference(scoring.exact), ScalarReference(matrix)),
            detail,
        )
        append_event(
            events,
            dict(
                stage="scalar",
                game=game,
                arm=arm,
                scalar_error_chips=native["maximum_error_chips"],
            ),
        )
        if (
            native["maximum_error_chips"]
            >= settings["absolute_error_tolerance_chips_strict"]
        ):
            raise ArithmeticError("independent scalar mismatch")
        published: dict[str, Any] = json.loads(
            (root / RETURNS / f"{game}.json").read_bytes()
        )
        if published["game"] != game:
            raise ArithmeticError("published exact-return game changed")
        returns = []
        for style_index, style in enumerate(settings["opponents"]):
            if published["opponents"][style_index]["opponent"] != style:
                raise ArithmeticError("published fixed-opponent order changed")
            observed, mass = forward_return(
                tree,
                fixed_opponent_policy(tree, bot, style),
                settings["probability_tolerance"],
            )
            expected = published["opponents"][style_index][
                "signed_chips" if arm_offset == 0 else "candidate_chips"
            ]
            returned = dict(
                opponent=style,
                observed_chips=observed,
                published_chips=expected,
                error_chips=abs(observed - expected),
                terminal_mass=mass,
            )
            returns.append(returned)
            append_event(events, dict(stage="return", game=game, arm=arm, **returned))
            if (
                returned["error_chips"]
                >= settings["absolute_error_tolerance_chips_strict"]
            ):
                raise ArithmeticError("independent fixed-opponent root mismatch")
        row.update(
            scalar_error_chips=native["maximum_error_chips"],
            native_metrics=native["native_metrics"],
            returns=returns,
            reference_runtime=runtime,
        )
    row.update(
        seconds=time.perf_counter() - started,
        cpu_seconds=time.process_time() - cpu_started,
        peak_rss_bytes=peak_rss(),
    )
    if row["peak_rss_bytes"] >= settings["rss_cap_bytes_strict"]:
        raise ArithmeticError("child RSS cap reached")
    if not score_blind and (
        row["scalar_error_chips"] >= settings["absolute_error_tolerance_chips_strict"]
        or any(
            r["error_chips"] >= settings["absolute_error_tolerance_chips_strict"]
            for r in row["returns"]
        )
    ):
        raise ArithmeticError(
            "independent policy check disagrees with published own result"
        )
    return row
