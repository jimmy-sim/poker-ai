"""Read-only exact suffix from pinned cumulative linear strategy masses."""

import json
from pathlib import Path
from typing import Any

import numpy as np

from known_turn_late_window.plan import ARM, folder
from poker_ai.evaluation.averaging_history_artifacts import decode_mass
from poker_ai.evaluation.averaging_history_math import coverage, window_mass
from poker_ai.finite import FloatArray
from poker_ai.postflop.controlled_checkpoints import read_snapshot
from poker_ai.postflop.controlled_scoring import ScoringContext
from poker_ai.postflop.learning_artifacts import sha
from poker_ai.postflop.matrix import MatrixTree


def _capture(summary: dict[str, Any], work: int) -> dict[str, Any]:
    rows = [
        row
        for row in summary["captures"]
        if row["metadata"]["work_label"] == work
        and row["metadata"]["readout"] == "linear_average"
    ]
    if len(rows) != 1:
        raise ArithmeticError("fixed signed linear capture missing or duplicated")
    return dict(rows[0])


def _mass(
    source: Path,
    tree: MatrixTree,
    events: list[dict[str, Any]],
    capture: dict[str, Any],
) -> FloatArray:
    metadata = dict(capture["metadata"], readout="linear")
    filename = f"{metadata['work_label']}-linear-mass.json.gz"
    matches = [
        row for row in events if row["kind"] == "mass" and row["file"] == filename
    ]
    if len(matches) != 1 or matches[0]["metadata"] != metadata:
        raise ArithmeticError("fixed cumulative mass event missing or changed")
    return decode_mass(
        (source / filename).read_bytes(),
        tree,
        dict(**metadata, receipt=matches[0]["receipt"], metadata_sha256=sha(metadata)),
    )


def suffix(
    root: Path,
    scoring: ScoringContext,
    item: dict[str, Any],
    summary: dict[str, Any],
) -> tuple[FloatArray, FloatArray, dict[str, Any], dict[str, Any]]:
    """Subtract only 10m from 40m raw mass; never edit the saved path."""
    tree = scoring.partition
    if not isinstance(tree, MatrixTree) or len(tree.keys) != 8340:
        raise ArithmeticError("fixed exact-turn tree changed")
    source = folder(root, item["path_index"])
    if (
        summary["path"]
        != dict(index=item["path_index"], game=item["game"], arm=ARM, seed=0)
        or summary["labels"] != [10_000_000, 20_000_000, 40_000_000]
        or summary["final_work"] != 40_205_562
        or summary["recall_violations"] != 0
        or len(summary["captures"]) != 6
    ):
        raise ArithmeticError("saved signed source path changed")
    earlier = _capture(summary, 10_000_000)
    later = _capture(summary, 40_000_000)
    if (
        earlier["metadata"]["total_work"] != 10_117_956
        or later["metadata"]["total_work"] != 40_205_562
        or later["receipt"]["policy_sha256"] != item["control_policy_sha256"]
    ):
        raise ArithmeticError("fixed mass crossing or control hash changed")
    events = [
        json.loads(line) for line in (source / "events.jsonl").read_text().splitlines()
    ]
    if (
        len(events) != 12
        or sum(row["kind"] == "mass" for row in events) != 3
        or sum(row["kind"] == "capture" for row in events) != 6
    ):
        raise ArithmeticError("complete source event inventory changed")
    prior = _mass(source, tree, events, earlier)
    final = _mass(source, tree, events, later)
    increment = window_mass(tree, prior, final)
    candidate = tree.normalize(increment)
    tree.validate_policy(candidate)
    control = read_snapshot(
        source / later["file"], tree, later["receipt"], later["metadata"]
    )
    if not np.all(np.isfinite(candidate)):
        raise ArithmeticError("late-window candidate nonfinite")
    first = np.unique(scoring.exact_to_partition, return_index=True)[1]
    river = (scoring.river_masks[0] | scoring.river_masks[1])[first]
    support = coverage(tree, increment, river)
    return candidate, control, support, later
