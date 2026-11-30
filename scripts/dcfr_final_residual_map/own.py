"""One bounded read-only trace of four final saved DCFR averages."""

import json
import math
import os
import resource
import sys
import time
from pathlib import Path
from typing import Any

from known_mixture_residual_map.math import summarize
from known_turn_standard_dcfr.plan import ARM, GAMES, context
from medium_dry_b8.report import row_identity

from dcfr_final_residual_map.gate import (
    clean_head,
    require_admission,
    source_fingerprint,
)
from dcfr_final_residual_map.plan import contract
from poker_ai.postflop.controlled_checkpoints import read_snapshot
from poker_ai.postflop.matrix import MatrixTree
from poker_ai.postflop.reply_trace import trace_losses
from poker_ai.postflop.river_study import Deadline
from poker_ai.reproducibility import runtime_environment


def save(path: Path, record: dict[str, Any]) -> None:
    """Create and sync a complete or failing record without overwriting it."""
    with path.open("x") as stream:
        json.dump(record, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())


def rss_bytes() -> int:
    """Read process high-water RSS in bytes on macOS or Linux."""
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (
        1 if sys.platform == "darwin" else 1024
    )


def fixed_rows(report: dict[str, Any], game: str) -> set[int]:
    """Retain every already published PR #129 control-ranked row."""
    selected = {
        int(row["exact_info"]) for row in report["diagnostics"] if row["game"] == game
    }
    count = (10, 10, 12, 10)[GAMES.index(game)]
    if len(selected) != count:
        raise ArithmeticError("fixed control-ranked row set changed")
    return selected


def prior_case(report: dict[str, Any], game: str, arm: str) -> dict[str, Any]:
    """Require one exact published final average in a fixed game/arm."""
    found = [
        row
        for row in report["cases"]
        if row["game"] == game
        and row["arm"] == arm
        and row["readout"] == "average"
        and row["work_label"] == 40_000_000
    ]
    if len(found) != 1 or found[0]["seed"] != 0:
        raise ArithmeticError("published final average missing or duplicated")
    result: dict[str, Any] = found[0]
    return result


def trace_one(
    root: Path, index: int, data: dict[str, Any], report: dict[str, Any]
) -> dict[str, Any]:
    """Rank this saved candidate against its own opponent and continuation."""
    game = GAMES[index]
    scoring = context(root, game)
    tree = scoring.exact
    if (
        not isinstance(tree, MatrixTree)
        or len(tree.keys) != data["exact_rows_per_game"]
    ):
        raise ArithmeticError("fixed exact tree changed")
    folder = root / "results/known-turn-standard-dcfr/own/study" / f"path{index:02d}"
    summary: dict[str, Any] = json.loads((folder / "summary.json").read_bytes())
    if (
        summary["status"] != "completed"
        or summary["path"] != dict(index=index, game=game, arm=ARM, seed=0)
        or summary["binding"] != data["binding_fingerprint"]
        or summary["recall_violations"] != 0
        or len(summary["captures"]) != 6
    ):
        raise ArithmeticError("fixed final DCFR path changed")
    captures = [
        row
        for row in summary["captures"]
        if row["metadata"]["work_label"] == data["work_label"]
        and row["metadata"]["readout"] == data["readout"]
    ]
    if len(captures) != 1:
        raise ArithmeticError("final average capture missing or duplicated")
    capture = captures[0]
    expected = data["policy_paths"][index]
    if capture["file"] != Path(expected["path"]).name:
        raise ArithmeticError("fixed average filename changed")
    policy = read_snapshot(
        folder / capture["file"],
        scoring.partition,
        capture["receipt"],
        capture["metadata"],
    )
    expanded = scoring.expand(policy)
    traces = [
        trace_losses(tree, expanded, seat, tolerance=data["arithmetic_tolerance_chips"])
        for seat in (0, 1)
    ]
    gains = (traces[0].losses + traces[1].losses) / 2
    candidate = prior_case(report, game, ARM)
    scalar = candidate["exploitability_chips"]
    if (
        candidate["policy_sha256"] != capture["receipt"]["policy_sha256"]
        or candidate["recall_violations"] != 0
        or abs(math.fsum(trace.gain for trace in traces) / 2 - scalar)
        > data["arithmetic_tolerance_chips"]
    ):
        raise ArithmeticError("saved candidate scalar or policy changed")
    identities = [row_identity(tree, info) for info in range(len(tree.keys))]
    streets = tuple(str(row["street"]) for row in identities)
    routing = summarize(
        gains,
        streets,
        scalar,
        tolerance=data["arithmetic_tolerance_chips"],
        nonnegative_slack=data["row_nonnegative_slack_chips"],
    )
    for street, field in (
        ("TURN", "turn_contribution_chips"),
        ("RIVER", "river_contribution_chips"),
    ):
        if (
            abs(routing["streets"][street]["gain_chips"] - candidate[field])
            > data["arithmetic_tolerance_chips"]
        ):
            raise ArithmeticError("published street contribution changed")
    selected = fixed_rows(report, game)
    selected.update(routing["streets"]["TURN"]["top_five_indices"])
    selected.update(routing["streets"]["RIVER"]["top_five_indices"])
    control = prior_case(report, game, "signed_full_exact_turn_river")
    control_turn = control["turn_row_contributions_chips"]
    control_river = control["river_row_contributions_chips"]
    if len(control_turn) != len(tree.keys) or len(control_river) != len(tree.keys):
        raise ArithmeticError("published control row vector changed")
    decisions = []
    for info in sorted(selected):
        identity = identities[info]
        seat = int(identity["seat"])
        width = len(identity["legal_actions"])
        trace = traces[seat]
        decisions.append(
            {
                **identity,
                "candidate_saved_probabilities": expanded[info, :width].tolist(),
                "candidate_counterfactual_reach": float(
                    trace.counterfactual_mass[info]
                ),
                "candidate_saved_prefix_reach": float(trace.saved_reach_mass[info]),
                "candidate_alternative_action_values_chips": trace.conditional_values[
                    info, :width
                ].tolist(),
                "candidate_additive_gain_chips": float(gains[info]),
                "published_control_additive_gain_chips": float(
                    control_turn[info] + control_river[info]
                ),
            }
        )
    if rss_bytes() >= data["peak_rss_bytes_exclusive"]:
        raise MemoryError("final residual-map RSS cap reached")
    return {
        "game": game,
        "index": index,
        "candidate_policy_sha256": capture["receipt"]["policy_sha256"],
        "published_exploitability_chips": scalar,
        "summary": routing,
        "candidate_row_gains_chips": gains.tolist(),
        "decisions": decisions,
        "peak_rss_bytes": rss_bytes(),
    }


def run(root: Path, output: Path) -> None:
    """Retain each completed game and any failure, allowing no overwrite."""
    started = time.perf_counter()
    data = contract(root)
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    require_admission(root, fingerprint)
    if output.exists():
        raise FileExistsError("retain existing final residual-map attempt")
    output.mkdir(parents=True)
    save(
        output / "started.json",
        {
            "head": head,
            "source_fingerprint": fingerprint,
            "runtime": runtime_environment(),
        },
    )
    deadline = Deadline(data["own_cap_seconds"] - data["failure_save_reserve_seconds"])
    report: dict[str, Any] = json.loads(
        (root / "results/known-turn-standard-dcfr/report/report.json").read_bytes()
    )
    if (
        report["status"] != "completed"
        or report["source_fingerprint"] != data["binding_fingerprint"]
    ):
        raise ArithmeticError("published DCFR report changed")
    completed: list[str] = []
    try:
        for index, game in enumerate(GAMES):
            deadline.check()
            row = trace_one(root, index, data, report)
            save(output / f"game{index:02d}.json", row)
            completed.append(game)
            deadline.check()
        save(
            output / "result.json",
            {
                "status": "completed",
                "head": head,
                "source_fingerprint": fingerprint,
                "games": completed,
                "seconds": time.perf_counter() - started,
                "peak_rss_bytes": rss_bytes(),
            },
        )
    except BaseException as error:
        save(
            output / "failure.json",
            {
                "status": "failed",
                "head": head,
                "completed_games": completed,
                "error_type": type(error).__name__,
                "error": str(error),
                "seconds": time.perf_counter() - started,
                "peak_rss_bytes": rss_bytes(),
            },
        )
        raise
