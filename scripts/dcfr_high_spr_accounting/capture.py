"""Capture unchanged DCFR policies with an isolated mass-accounting guard."""

import json
import os
from pathlib import Path
from typing import Any

import numpy as np
from known_turn_standard_dcfr.learning import train
from known_turn_standard_dcfr.learning_kernel import DiscountedTrainer
from medium_dry_full.learning import FullPoint
from turn_exact_transfer.learning import PathSpec

from dcfr_high_spr_accounting.accounting import project_and_check
from poker_ai.evaluation.averaging_history_artifacts import decode_mass, write_mass
from poker_ai.evaluation.averaging_history_math import coverage
from poker_ai.finite import FloatArray
from poker_ai.postflop.controlled_checkpoints import read_snapshot, write_snapshot
from poker_ai.postflop.controlled_scoring import ScoringContext
from poker_ai.postflop.controlled_training import ControlledTrainer
from poker_ai.postflop.learning_artifacts import sha
from poker_ai.postflop.learning_training import score_data
from poker_ai.postflop.matrix import MatrixTree, recall_violations
from poker_ai.postflop.parallel_profile import same
from poker_ai.postflop.range_reply import compare
from poker_ai.postflop.river_study import Deadline

READOUTS = ("current", "average")


def _write(path: Path, row: dict[str, Any]) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    if path.exists() or temporary.exists():
        raise FileExistsError("retain existing full-pass record")
    temporary.write_text(json.dumps(row, sort_keys=True, indent=2) + "\n")
    temporary.replace(path)


def _event(path: Path, row: dict[str, Any]) -> None:
    with path.open("a") as stream:
        stream.write(json.dumps(row, sort_keys=True, allow_nan=False) + "\n")
        stream.flush()
        os.fsync(stream.fileno())


def capture_path(
    scoring: ScoringContext,
    path: PathSpec,
    folder: Path,
    binding: str,
    labels: tuple[int, ...],
    deadline: Deadline,
) -> dict[str, Any]:
    """Retain each deterministic first-crossing policy and any failure event."""
    if (
        len(binding) != 64
        or any(c not in "0123456789abcdef" for c in binding)
        or not labels
        or labels != tuple(sorted(set(labels)))
    ):
        raise ValueError("source binding or labels invalid")
    index, game, arm = path.index, path.game, path.arm
    folder.mkdir(parents=True, exist_ok=False)
    events = folder / "events.jsonl"
    identity = dict(index=index, game=game, arm=arm, seed=path.seed)
    _event(events, dict(kind="started", path=identity, binding=binding, labels=labels))
    result: list[dict[str, Any]] = []
    warm: dict[str, Any] | None = None
    tree = scoring.partition
    first = np.unique(scoring.exact_to_partition, return_index=True)[1]
    river = (scoring.river_masks[0] | scoring.river_masks[1])[first]
    try:
        violations = recall_violations(tree) if isinstance(tree, MatrixTree) else 0
        if violations:
            raise ArithmeticError("full-pass representation violates recall")

        def at_warm(solver: ControlledTrainer) -> None:
            nonlocal warm
            mass = solver.strategy_sum.copy()
            meta = dict(path_index=index, binding=binding, origin="warm")
            receipt = write_mass(folder / "warm-mass.json.gz", tree, mass, meta)
            warm = dict(metadata=meta, receipt=receipt)
            _event(events, dict(kind="warm", **warm))

        def at(
            point: FullPoint,
            solver: ControlledTrainer,
            policies: dict[str, FloatArray],
        ) -> None:
            if not isinstance(solver, DiscountedTrainer):
                raise ArithmeticError("isolated DCFR mass tracker required")
            for label in point.labels:
                common = dict(
                    path_index=index,
                    game=game,
                    arm=arm,
                    seed=path.seed,
                    binding=binding,
                    work_label=label,
                    iteration=point.iteration,
                    total_work=point.total_work,
                    previous_work=point.previous_work,
                    overshoot=point.total_work - label,
                    guard_sha256=point.guard_sha256,
                    rng_state=solver.rng.bit_generator.state,
                )
                mass = solver.strategy_sum.copy()
                mass_meta = dict(**common, readout="average")
                mass_name = f"{label}-average-mass.json.gz"
                mass_receipt = write_mass(folder / mass_name, tree, mass, mass_meta)
                _event(
                    events,
                    dict(
                        kind="mass",
                        file=mass_name,
                        metadata=mass_meta,
                        receipt=mass_receipt,
                    ),
                )
                post_mass = solver.post_warm_strategy_sum.copy()
                post_meta = dict(**common, readout="post_warm_average_mass")
                post_name = f"{label}-post-warm-mass.json.gz"
                post_receipt = write_mass(
                    folder / post_name, tree, post_mass, post_meta
                )
                _event(
                    events,
                    dict(
                        kind="mass",
                        file=post_name,
                        metadata=post_meta,
                        receipt=post_receipt,
                    ),
                )
                if warm is None:
                    raise ArithmeticError("warm mass missing before projection")
                warm_mass = decode_mass(
                    (folder / "warm-mass.json.gz").read_bytes(),
                    tree,
                    dict(
                        **warm["metadata"],
                        receipt=warm["receipt"],
                        metadata_sha256=sha(warm["metadata"]),
                    ),
                )
                projected, accounting = project_and_check(
                    tree,
                    warm_mass,
                    mass,
                    post_mass,
                    point.iteration,
                    policies["average"],
                )
                projected_meta = dict(**common, readout="projected_average_mass")
                projected_name = f"{label}-projected-average-mass.json.gz"
                projected_receipt = write_mass(
                    folder / projected_name, tree, projected, projected_meta
                )
                _event(
                    events,
                    dict(
                        kind="mass",
                        file=projected_name,
                        metadata=projected_meta,
                        receipt=projected_receipt,
                    ),
                )
                for name in READOUTS:
                    deadline.check()
                    policy = policies[name]
                    meta = dict(**common, readout=name)
                    filename = f"{label}-{name}.json.gz"
                    receipt = write_snapshot(folder / filename, tree, policy, meta)
                    score = score_data(scoring, scoring.score(policy))
                    support = None
                    if name == "average":
                        support = dict(
                            whole=coverage(tree, mass, river),
                            post_warm=coverage(tree, post_mass, river),
                        )
                    row = dict(
                        file=filename,
                        metadata=meta,
                        receipt=receipt,
                        score=score,
                        support=support,
                        accounting=accounting if name == "average" else None,
                        information_rows=len(tree.keys),
                        tree_nodes=len(tree.player),
                        padded_width=tree.legal.shape[1],
                    )
                    _event(events, dict(kind="capture", row=row))
                    result.append(row)

        solver = train(tree, labels, deadline, at, at_warm)
        if len(result) != len(labels) * len(READOUTS) or warm is None:
            raise ArithmeticError("incomplete full-pass readouts or warm mass")
        summary = dict(
            status="completed",
            path=identity,
            binding=binding,
            labels=list(labels),
            final_work=solver.nodes_visited,
            final_iteration=solver.iteration,
            recall_violations=0,
            warm=warm,
            captures=result,
        )
        _write(folder / "summary.json", summary)
        _event(events, dict(kind="completed", summary_sha256=sha(summary)))
        return summary
    except BaseException as error:
        _event(
            events,
            dict(kind="failed_retained", type=type(error).__name__, reason=str(error)),
        )
        raise


def replay_path(scoring: ScoringContext, folder: Path) -> dict[str, Any]:
    """Recompute saved own values and reach coverage without training."""
    summary: dict[str, Any] = json.loads((folder / "summary.json").read_bytes())
    if summary["status"] != "completed":
        raise ArithmeticError("incomplete full-pass path")
    tree = scoring.partition
    violations = recall_violations(tree) if isinstance(tree, MatrixTree) else 0
    if summary.get("recall_violations") != 0 or violations:
        raise ArithmeticError("full-pass recall changed")
    rows = summary["captures"]
    if len(rows) != len(summary["labels"]) * len(READOUTS):
        raise ArithmeticError("missing fixed full-pass readout")
    events = [
        json.loads(line) for line in (folder / "events.jsonl").read_text().splitlines()
    ]
    if (
        not events
        or events[0]["kind"] != "started"
        or events[-1] != dict(kind="completed", summary_sha256=sha(summary))
        or sum(event["kind"] == "capture" for event in events) != len(rows)
        or sum(event["kind"] == "mass" for event in events)
        != 3 * len(summary["labels"])
        or sum(event["kind"] == "warm" for event in events) != 1
    ):
        raise ArithmeticError("full-pass event inventory changed")
    warm_row = summary["warm"]
    warm_meta = warm_row["metadata"]
    warm = decode_mass(
        (folder / "warm-mass.json.gz").read_bytes(),
        tree,
        dict(
            **warm_meta,
            receipt=warm_row["receipt"],
            metadata_sha256=sha(warm_meta),
        ),
    )
    first = np.unique(scoring.exact_to_partition, return_index=True)[1]
    river = (scoring.river_masks[0] | scoring.river_masks[1])[first]
    for row in rows:
        meta = row["metadata"]
        policy = read_snapshot(folder / row["file"], tree, row["receipt"], meta)
        actual = score_data(scoring, scoring.score(policy))
        if compare(actual, row["score"]) > 1e-9:
            raise ArithmeticError("own full-pass score changed on replay")
        if meta["readout"] == "current":
            if row["support"] is not None:
                raise ArithmeticError("current policy has no average support")
            continue
        mass_file = folder / f"{meta['work_label']}-average-mass.json.gz"
        matches = [
            event["receipt"]
            for event in events
            if event["kind"] == "mass" and event["file"] == mass_file.name
        ]
        if len(matches) != 1:
            raise ArithmeticError("missing or duplicate cumulative mass")
        mass_meta = dict(meta, readout="average")
        mass = decode_mass(
            mass_file.read_bytes(),
            tree,
            dict(**mass_meta, receipt=matches[0], metadata_sha256=sha(mass_meta)),
        )
        post_file = folder / f"{meta['work_label']}-post-warm-mass.json.gz"
        post_matches = [
            event["receipt"]
            for event in events
            if event["kind"] == "mass" and event["file"] == post_file.name
        ]
        if len(post_matches) != 1:
            raise ArithmeticError("missing or duplicate post-warm mass")
        post_meta = dict(meta, readout="post_warm_average_mass")
        post = decode_mass(
            post_file.read_bytes(),
            tree,
            dict(
                **post_meta,
                receipt=post_matches[0],
                metadata_sha256=sha(post_meta),
            ),
        )
        projected_file = folder / f"{meta['work_label']}-projected-average-mass.json.gz"
        projected_matches = [
            event["receipt"]
            for event in events
            if event["kind"] == "mass" and event["file"] == projected_file.name
        ]
        if len(projected_matches) != 1:
            raise ArithmeticError("missing or duplicate projected mass")
        projected_meta = dict(meta, readout="projected_average_mass")
        saved_projected = decode_mass(
            projected_file.read_bytes(),
            tree,
            dict(
                **projected_meta,
                receipt=projected_matches[0],
                metadata_sha256=sha(projected_meta),
            ),
        )
        projected, accounting = project_and_check(
            tree, warm, mass, post, meta["iteration"], policy
        )
        if (
            not np.array_equal(projected, saved_projected)
            or accounting != row["accounting"]
        ):
            raise ArithmeticError("projected DCFR accounting changed on replay")
        whole = coverage(tree, mass, river)
        post_support = coverage(tree, post, river)
        if not same(whole, row["support"]["whole"]) or not same(
            post_support, row["support"]["post_warm"]
        ):
            raise ArithmeticError("full-pass coverage changed on replay")
    return summary
