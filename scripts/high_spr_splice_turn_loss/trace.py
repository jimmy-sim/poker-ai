"""One bounded replay of authenticated saved-policy turn decisions."""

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
from medium_dry_b8.report import row_identity
from turn_exact_transfer.report import trace

from high_spr_splice_turn_loss.analysis import TOLERANCE, reconcile_case
from high_spr_splice_turn_loss.gate import (
    ADMISSION,
    PROOF,
    SOURCE,
    clean_head,
    require_stage,
    source_fingerprint,
)
from high_spr_splice_turn_loss.plan import (
    CAP_SECONDS,
    FIXED_DRY_IDS,
    GAMES,
    MAX_RSS_BYTES,
    WORK_LABELS,
)
from poker_ai.postflop.controlled_checkpoints import read_snapshot
from poker_ai.postflop.matrix import MatrixTree, recall_violations
from poker_ai.postflop.reply_trace import trace_losses
from poker_ai.postflop.river_study import Deadline
from poker_ai.reproducibility import runtime_environment

PARENT_REPORT = Path("results/known-high-spr-dcfr-linear-average/report/result.json")
PARENT_CONTROL = Path("results/dcfr-high-spr-80m-new-physical/own/study")
PARENT_LINEAR = Path("results/known-high-spr-dcfr-linear-average/own/study")
SPLICE_OWN = Path("results/known-high-spr-street-splice/own")


def _save(path: Path, record: dict[str, Any]) -> None:
    """Flush a one-shot retained JSON record."""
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


def _gains(score: dict[str, Any], expected: float) -> list[float]:
    responses = score["responses"]
    if len(responses) != 2 or [row["target"] for row in responses] != [0, 1]:
        raise ArithmeticError("fixed two-seat best replies changed")
    gains = [
        row["exact_reply_value_chips"] - row["baseline_value_chips"]
        for row in responses
    ]
    if abs(math.fsum(gains) / 2 - expected) >= TOLERANCE:
        raise ArithmeticError("seat gains do not reconcile with published scalar")
    return gains


def _case_grids(
    root: Path,
) -> tuple[
    dict[tuple[str, str, int], dict[str, Any]],
    dict[tuple[str, int], dict[str, Any]],
]:
    prior = json.loads((root / PARENT_REPORT).read_bytes())
    rows = [row for row in prior["cases"] if row["readout"] == "average"]
    parents = {(row["game"], row["arm"], row["work_label"]): row for row in rows}
    expected_parent = {
        (game, arm, work)
        for game in GAMES
        for arm in ("gamma2_control", "dcfr_1p5_0_1_linear_average")
        for work in WORK_LABELS
    }
    if (
        prior["status"] != "completed"
        or len(rows) != 8
        or set(parents) != expected_parent
    ):
        raise ArithmeticError("published parent average grid changed")
    raw = json.loads((root / SPLICE_OWN / "result.json").read_bytes())
    splices = {(row["game"], row["work_label"]): row for row in raw["rows"]}
    expected_splice = {(game, work) for game in GAMES for work in WORK_LABELS}
    if (
        raw["status"] != "completed"
        or len(raw["rows"]) != 4
        or set(splices) != expected_splice
    ):
        raise ArithmeticError("published four-splice grid changed")
    return parents, splices


def _capture(summary: dict[str, Any], work: int, expected: str) -> dict[str, Any]:
    matches = [
        item
        for item in summary["captures"]
        if item["metadata"]["work_label"] == work
        and item["metadata"]["readout"] == "average"
    ]
    if len(matches) != 1 or matches[0]["receipt"]["policy_sha256"] != expected:
        raise ArithmeticError("saved parent policy identity changed")
    row: dict[str, Any] = matches[0]
    return row


def _observe(
    tree: MatrixTree,
    expanded: np.ndarray[Any, Any],
    traces: list[Any],
    expected: list[float],
    ids: list[int],
) -> list[dict[str, Any]]:
    observations = []
    for info in ids:
        identity = row_identity(tree, info)
        if identity["exact_info"] != info or identity["street"] != "TURN":
            raise ArithmeticError("selected exact turn identity changed")
        seat = traces[int(identity["seat"])]
        count = len(identity["legal_actions"])
        contribution = float((traces[0].losses[info] + traces[1].losses[info]) / 2)
        if abs(contribution - expected[info]) >= TOLERANCE:
            raise ArithmeticError("selected replay differs from published turn loss")
        observations.append(
            dict(
                **identity,
                saved_probabilities=expanded[info, :count].tolist(),
                counterfactual_reach=float(seat.counterfactual_mass[info]),
                saved_prefix_reach=float(seat.saved_reach_mass[info]),
                alternative_action_values_chips=seat.conditional_values[
                    info, :count
                ].tolist(),
                additive_contribution_chips=contribution,
            )
        )
    return observations


def run(root: Path, output: Path) -> None:
    """Read only the fixed saved policies and retain all ranked cases."""
    head = clean_head(root)
    source = source_fingerprint(root)
    for stage, status in (
        (SOURCE, "source_qualified"),
        (PROOF, "proved"),
        (ADMISSION, "admitted"),
    ):
        require_stage(root, stage, status, source)
    if output.exists():
        raise FileExistsError("retain any previous PR152 trace attempt")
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
    started = time.perf_counter()
    deadline = Deadline(CAP_SECONDS - 120)
    cases: list[dict[str, Any]] = []
    observations: list[dict[str, Any]] = []
    policy_readouts: list[dict[str, Any]] = []
    try:
        parents, splices = _case_grids(root)
        for game in GAMES:
            deadline.check()
            scoring = context(root, game)
            tree = scoring.exact
            if not isinstance(tree, MatrixTree):
                raise ArithmeticError("exact finite tree required")
            if not np.array_equal(
                scoring.exact_to_partition, np.arange(len(tree.keys))
            ):
                raise ArithmeticError("exact information partition changed")
            if recall_violations(tree):
                raise ArithmeticError("exact tree perfect recall changed")
            river = scoring.river_masks[0] | scoring.river_masks[1]
            if river.shape != (len(tree.keys),) or river.dtype != np.bool_:
                raise ArithmeticError("exact street mask changed")
            turn = (~river).tolist()
            fixed = FIXED_DRY_IDS if game == GAMES[0] else ()
            case_by_work: dict[int, dict[str, Any]] = {}
            for work in (80_000_000, 40_000_000):
                control = parents[(game, "gamma2_control", work)]
                linear = parents[(game, "dcfr_1p5_0_1_linear_average", work)]
                splice = splices[(game, work)]
                case = reconcile_case(control, linear, splice, turn, fixed)
                case_by_work[work] = case
                cases.append(case)
                _event(output / "progress.jsonl", dict(kind="case", case=case))
                deadline.check()
            selected_ids = list(
                dict.fromkeys(
                    [*case_by_work[80_000_000]["ranking"]["selected_ids"], *fixed]
                )
            )
            control_path = (
                root / PARENT_CONTROL / ("path01" if game == GAMES[0] else "path07")
            )
            linear_path = (
                root / PARENT_LINEAR / ("path00" if game == GAMES[0] else "path01")
            )
            for arm, folder in (
                ("gamma2_control", control_path),
                ("dcfr_1p5_0_1_linear_average", linear_path),
            ):
                summary = (
                    json.loads((folder / "summary.json").read_bytes())
                    if arm == "gamma2_control"
                    else replay_path(scoring, folder)
                )
                for work in (80_000_000, 40_000_000):
                    deadline.check()
                    published = parents[(game, arm, work)]
                    capture = _capture(summary, work, published["policy_sha256"])
                    detail = trace(scoring, folder, capture)
                    if (
                        abs(
                            capture["score"]["metrics"]["exact_exploitability_chips"]
                            - published["exploitability_chips"]
                        )
                        >= TOLERANCE
                    ):
                        raise ArithmeticError("replayed parent scalar changed")
                    policy_readouts.append(
                        dict(
                            game=game,
                            arm=arm,
                            work_label=work,
                            game_value_player_zero_chips=capture["score"]["metrics"][
                                "value_player_zero_chips"
                            ],
                            best_reply_gains_chips=_gains(
                                capture["score"], published["exploitability_chips"]
                            ),
                            policy_bytes=published["policy_bytes"],
                            whole_coverage=published["whole_coverage"],
                            post_initial_river_coverage=published[
                                "post_initial_river_coverage"
                            ],
                            path_elapsed_seconds=summary.get("elapsed_seconds"),
                        )
                    )
                    rows = _observe(
                        tree,
                        detail["expanded"],
                        detail["traces"],
                        published["turn_row_contributions_chips"],
                        selected_ids,
                    )
                    for row in rows:
                        observations.append(
                            dict(game=game, arm=arm, work_label=work, **row)
                        )
                    _event(
                        output / "progress.jsonl",
                        dict(
                            kind="observation", game=game, arm=arm, work=work, rows=rows
                        ),
                    )
                    if _rss_bytes() >= MAX_RSS_BYTES:
                        raise MemoryError("strict diagnostic RSS cap reached")
            for work in (80_000_000, 40_000_000):
                deadline.check()
                published_splice = splices[(game, work)]
                expanded = read_snapshot(
                    root / SPLICE_OWN / published_splice["policy_file"],
                    tree,
                    published_splice["policy_receipt"],
                    published_splice["policy_metadata"],
                )
                traces = [
                    trace_losses(tree, expanded, seat, tolerance=TOLERANCE)
                    for seat in (0, 1)
                ]
                if (
                    abs(
                        math.fsum(item.gain for item in traces) / 2
                        - published_splice["exploitability_chips"]
                    )
                    >= TOLERANCE
                ):
                    raise ArithmeticError("replayed splice scalar changed")
                policy_readouts.append(
                    dict(
                        game=game,
                        arm="street_splice",
                        work_label=work,
                        game_value_player_zero_chips=published_splice["score"][
                            "metrics"
                        ]["value_player_zero_chips"],
                        best_reply_gains_chips=_gains(
                            published_splice["score"],
                            published_splice["exploitability_chips"],
                        ),
                        policy_bytes=(
                            root / SPLICE_OWN / published_splice["policy_file"]
                        )
                        .stat()
                        .st_size,
                        whole_coverage=published_splice["whole_coverage"],
                        post_initial_river_coverage=published_splice[
                            "post_initial_river_coverage"
                        ],
                        path_elapsed_seconds=published_splice["elapsed_seconds"],
                        peak_rss_bytes=published_splice["peak_rss_bytes"],
                    )
                )
                rows = _observe(
                    tree,
                    expanded,
                    traces,
                    published_splice["exact_row_contributions_chips"],
                    selected_ids,
                )
                for row in rows:
                    observations.append(
                        dict(game=game, arm="street_splice", work_label=work, **row)
                    )
                _event(
                    output / "progress.jsonl",
                    dict(
                        kind="observation",
                        game=game,
                        arm="street_splice",
                        work=work,
                        rows=rows,
                    ),
                )
                if _rss_bytes() >= MAX_RSS_BYTES:
                    raise MemoryError("strict diagnostic RSS cap reached")
        if len(cases) != 4:
            raise ArithmeticError("four fixed full-row cases required")
        expected = sum(
            len(
                set(
                    [
                        *next(
                            row
                            for row in cases
                            if row["game"] == game and row["work_label"] == 80_000_000
                        )["ranking"]["selected_ids"],
                        *(FIXED_DRY_IDS if game == GAMES[0] else ()),
                    ]
                )
            )
            * 6
            for game in GAMES
        )
        if len(observations) != expected:
            raise ArithmeticError("complete selected observation grid required")
        elapsed = time.perf_counter() - started
        if elapsed >= CAP_SECONDS or _rss_bytes() >= MAX_RSS_BYTES:
            raise ArithmeticError("diagnostic whole runtime or memory cap failed")
        _save(
            output / "result.json",
            dict(
                status="completed_read_only",
                head=head,
                source_fingerprint=source,
                whole_seconds=elapsed,
                peak_rss_bytes=_rss_bytes(),
                assumptions=(
                    "Each saved snapshot has its own fixed opponent and optimized "
                    "best-reply continuation; cross-policy rows are descriptive, "
                    "not causal action-swap gains or universal poker advice."
                ),
                cases=cases,
                observations=observations,
                policy_readouts=policy_readouts,
            ),
        )
    except BaseException as error:
        _save(
            output / "failure.json",
            dict(
                status="failed_retained",
                head=head,
                source_fingerprint=source,
                error=repr(error),
                whole_seconds=time.perf_counter() - started,
                peak_rss_bytes=_rss_bytes(),
                cases_completed=len(cases),
                observations_completed=len(observations),
            ),
        )
        raise
