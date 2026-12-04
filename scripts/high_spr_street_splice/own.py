"""One capped own-scorer run of four authenticated saved-average splices."""

import json
import math
import os
import resource
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
from high_spr_dcfr_linear_average.capture import replay_path
from high_spr_dcfr_linear_average.plan import context
from high_spr_river_loss_redistribution.plan import FIXED_IDS, GAMES
from medium_dry_b8.report import row_identity

from high_spr_street_splice.gate import (
    ADMISSION,
    PROOF,
    SOURCE,
    clean_head,
    require_stage,
    source_fingerprint,
)
from high_spr_street_splice.math import splice
from high_spr_street_splice.plan import (
    CONTROL,
    LINEAR,
    MAX_RSS_BYTES,
    RUN_CAP_SECONDS,
    WORK_LABELS,
    average_grid,
)
from poker_ai.postflop.controlled_checkpoints import read_snapshot, write_snapshot
from poker_ai.postflop.learning_training import score_data
from poker_ai.postflop.matrix import MatrixTree, recall_violations
from poker_ai.postflop.reply_trace import trace_losses
from poker_ai.postflop.river_study import Deadline
from poker_ai.reproducibility import runtime_environment


def _save(path: Path, record: dict[str, Any]) -> None:
    """Create, flush and retain a stage record without replacing old evidence."""
    with path.open("x") as stream:
        json.dump(record, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())


def _event(path: Path, record: dict[str, Any]) -> None:
    with path.open("a") as stream:
        stream.write(json.dumps(record, sort_keys=True, allow_nan=False) + "\n")
        stream.flush()
        os.fsync(stream.fileno())


def _rss_bytes() -> int:
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (
        1 if sys.platform == "darwin" else 1024
    )


def _capture(summary: dict[str, Any], work: int, expected: str) -> dict[str, Any]:
    matches = [
        item
        for item in summary["captures"]
        if item["metadata"]["work_label"] == work
        and item["metadata"]["readout"] == "average"
    ]
    if len(matches) != 1 or matches[0]["receipt"]["policy_sha256"] != expected:
        raise ArithmeticError("saved average checkpoint identity changed")
    result: dict[str, Any] = matches[0]
    return result


def _river_rows(tree: MatrixTree, mask: np.ndarray[Any, np.dtype[np.bool_]]) -> None:
    """Verify street mask against every acting player's visible board."""
    if mask.shape != (len(tree.keys),) or mask.dtype != np.bool_:
        raise ArithmeticError("exact river mask dimensions changed")
    for info in range(len(tree.keys)):
        state = tree.source.states[tree.source.representatives[info]]
        if state.dealer is None:
            raise ArithmeticError("exact decision lacks dealer state")
        board_size = len(state.dealer.observe(state.actor).board)
        if board_size not in (4, 5) or bool(mask[info]) != (board_size == 5):
            raise ArithmeticError("exact street mask differs from visible board")


def run(root: Path, output: Path) -> None:
    """Build four fixed composites once and retain each partial score."""
    started = time.perf_counter()
    head = clean_head(root)
    source = source_fingerprint(root)
    for stage, status in (
        (SOURCE, "source_qualified"),
        (PROOF, "proved"),
        (ADMISSION, "admitted"),
    ):
        require_stage(root, stage, status, source)
    grid = average_grid(root)
    if output.exists():
        raise FileExistsError("retain any prior PR151 own attempt")
    output.mkdir(parents=True)
    _save(
        output / "started.json",
        dict(
            status="started",
            head=head,
            source_fingerprint=source,
            runtime=runtime_environment(),
            games=list(GAMES),
            work_labels=list(WORK_LABELS),
        ),
    )
    deadline = Deadline(RUN_CAP_SECONDS - 120)
    rows: list[dict[str, Any]] = []
    try:
        for game in GAMES:
            deadline.check()
            scoring = context(root, game)
            tree = scoring.exact
            if not isinstance(tree, MatrixTree):
                raise ArithmeticError("exact finite tree required")
            if not np.array_equal(
                scoring.exact_to_partition, np.arange(len(tree.keys))
            ):
                raise ArithmeticError("published exact information partition changed")
            river_mask = scoring.river_masks[0] | scoring.river_masks[1]
            _river_rows(tree, river_mask)
            if recall_violations(tree):
                raise ArithmeticError("exact tree perfect recall changed")
            control_path = root / CONTROL / ("path01" if game == GAMES[0] else "path07")
            linear_path = root / LINEAR / ("path00" if game == GAMES[0] else "path01")
            control_summary = json.loads((control_path / "summary.json").read_bytes())
            linear_summary = replay_path(scoring, linear_path)
            for work in WORK_LABELS:
                deadline.check()
                control_record = grid[(game, "gamma2_control", work)]
                linear_record = grid[(game, "dcfr_1p5_0_1_linear_average", work)]
                control_capture = _capture(
                    control_summary, work, control_record["policy_sha256"]
                )
                linear_capture = _capture(
                    linear_summary, work, linear_record["policy_sha256"]
                )
                whole_coverage = min(
                    float(control_capture["support"]["whole"]["all"]["row_fraction"]),
                    float(linear_capture["support"]["whole"]["all"]["row_fraction"]),
                )
                post_initial_river_coverage = float(
                    control_capture["support"]["post_warm"]["river"]["row_fraction"]
                )
                if whole_coverage != 1.0 or not 0 <= post_initial_river_coverage <= 1:
                    raise ArithmeticError("saved selected-parent support changed")
                if (
                    control_capture["metadata"]["total_work"]
                    != linear_capture["metadata"]["total_work"]
                ):
                    raise ArithmeticError("saved parent work differs")
                control = read_snapshot(
                    control_path / control_capture["file"],
                    tree,
                    control_capture["receipt"],
                    control_capture["metadata"],
                )
                linear = read_snapshot(
                    linear_path / linear_capture["file"],
                    tree,
                    linear_capture["receipt"],
                    linear_capture["metadata"],
                )
                candidate = splice(linear, control, tree.legal, river_mask)
                tree.validate_policy(candidate)
                metadata = dict(
                    game=game,
                    work_label=work,
                    total_work=control_capture["metadata"]["total_work"],
                    seed_label=0,
                    readout="street_splice",
                    turn_parent_sha256=linear_capture["receipt"]["policy_sha256"],
                    river_parent_sha256=control_capture["receipt"]["policy_sha256"],
                    source_fingerprint=source,
                )
                filename = f"{game}-{work}-splice.json.gz"
                receipt = write_snapshot(output / filename, tree, candidate, metadata)
                own = scoring.score(candidate)
                score = score_data(scoring, own)
                chips = float(score["metrics"]["exact_exploitability_chips"])
                if not math.isfinite(chips) or chips < -1e-12:
                    raise ArithmeticError("invalid composite exploitability")
                traces = [
                    trace_losses(tree, candidate, seat, tolerance=1e-9)
                    for seat in (0, 1)
                ]
                losses = (traces[0].losses + traces[1].losses) / 2
                error = max(
                    abs(math.fsum(trace.gain for trace in traces) / 2 - chips),
                    abs(math.fsum(float(v) for v in losses) - chips),
                    *(trace.accounting_error for trace in traces),
                )
                if error >= 1e-9 or np.any(losses < -1e-12):
                    raise ArithmeticError("composite exact-row accounting failed")
                turn_chips = math.fsum(float(v) for v in losses[~river_mask])
                river_chips = math.fsum(float(v) for v in losses[river_mask])
                if abs(turn_chips + river_chips - chips) >= 1e-9:
                    raise ArithmeticError("composite street accounting failed")
                selected = []
                for info in FIXED_IDS[game]:
                    identity = row_identity(tree, info)
                    trace = traces[int(tree.owners[info])]
                    selected.append(
                        dict(
                            **identity,
                            saved_probabilities=candidate[
                                info, : len(tree.actions[info])
                            ].tolist(),
                            counterfactual_reach=float(trace.counterfactual_mass[info]),
                            saved_prefix_reach=float(trace.saved_reach_mass[info]),
                            alternative_action_values_chips=trace.conditional_values[
                                info, : len(tree.actions[info])
                            ].tolist(),
                            additive_contribution_chips=float(losses[info]),
                        )
                    )
                row = dict(
                    game=game,
                    work_label=work,
                    total_work=metadata["total_work"],
                    policy_file=filename,
                    policy_receipt=receipt,
                    policy_metadata=metadata,
                    score=score,
                    exploitability_chips=chips,
                    exploitability_fraction_initial_pot=chips / 4,
                    control_exploitability_chips=control_record["exploitability_chips"],
                    linear_parent_exploitability_chips=linear_record[
                        "exploitability_chips"
                    ],
                    turn_contribution_chips=turn_chips,
                    river_contribution_chips=river_chips,
                    exact_row_contributions_chips=losses.tolist(),
                    selected_rows=selected,
                    whole_coverage=whole_coverage,
                    post_initial_river_coverage=post_initial_river_coverage,
                    inherited_river_support=control_capture["support"],
                    inherited_turn_support=linear_capture["support"],
                    recall_violations=0,
                    maximum_accounting_error_chips=error,
                    elapsed_seconds=time.perf_counter() - started,
                    peak_rss_bytes=_rss_bytes(),
                )
                _event(output / "events.jsonl", dict(kind="case", row=row))
                rows.append(row)
                if _rss_bytes() >= MAX_RSS_BYTES:
                    raise MemoryError("PR151 strict RSS cap reached")
        elapsed = time.perf_counter() - started
        if (
            len(rows) != 4
            or elapsed >= RUN_CAP_SECONDS
            or _rss_bytes() >= MAX_RSS_BYTES
        ):
            raise ArithmeticError("PR151 own fixed grid or resource cap failed")
        _save(
            output / "result.json",
            dict(
                status="completed",
                head=head,
                source_fingerprint=source,
                elapsed_seconds=elapsed,
                peak_rss_bytes=_rss_bytes(),
                rows=rows,
            ),
        )
    except BaseException as error:
        _save(
            output / "failure.json",
            dict(
                status="failed_retained",
                head=head,
                source_fingerprint=source,
                complete_rows=len(rows),
                elapsed_seconds=time.perf_counter() - started,
                peak_rss_bytes=_rss_bytes(),
                error_type=type(error).__name__,
                error=str(error),
            ),
        )
        raise
