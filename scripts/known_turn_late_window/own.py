"""One capped read-only suffix-policy construction and own scoring run."""

import resource
import sys
import time
from pathlib import Path
from typing import Any

from known_turn_clipped_transfer.native import save
from turn_exact_transfer.capture import replay_path

from known_turn_late_window.gate import (
    clean_head,
    require_admission,
    source_fingerprint,
)
from known_turn_late_window.plan import GAMES, context, contract, folder
from known_turn_late_window.policy import suffix
from poker_ai.postflop.controlled_checkpoints import write_snapshot
from poker_ai.postflop.learning_training import score_data
from poker_ai.postflop.river_study import Deadline

MAX_RSS = 1_500_000_000


def rss_bytes() -> int:
    """Peak process resident bytes; Darwin ru_maxrss is already bytes."""
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return int(peak * (1 if sys.platform == "darwin" else 1024))


def run(root: Path, output: Path) -> None:
    """Construct and save exactly four suffixes, never restarting a path."""
    data = contract(root)
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    require_admission(root, fingerprint)
    started = time.perf_counter()
    deadline = Deadline(780)
    output.mkdir(parents=True, exist_ok=False)
    save(
        output / "started.json",
        dict(
            status="started",
            head=head,
            source_fingerprint=fingerprint,
            games=list(GAMES),
        ),
    )
    rows: list[dict[str, Any]] = []
    try:
        # Validate every archived path and both mass receipts before the first
        # new score. A late missing prerequisite must not leave a partial grid.
        prepared = []
        for index, item in enumerate(data["inputs"]):
            deadline.check()
            game = GAMES[index]
            if item["game"] != game:
                raise ArithmeticError("fixed late-window game order changed")
            scoring = context(root, game)
            prior = folder(root, item["path_index"])
            summary = replay_path(scoring, prior)
            policy, control, support, old_capture = suffix(root, scoring, item, summary)
            scoring.partition.validate_policy(control)
            prepared.append(
                (index, item, game, scoring, summary, policy, support, old_capture)
            )
        for (
            index,
            item,
            game,
            scoring,
            summary,
            policy,
            support,
            old_capture,
        ) in prepared:
            deadline.check()
            candidate_score = score_data(scoring, scoring.score(policy))
            if (
                candidate_score["metrics"]["exact_exploitability_chips"] < 0
                or old_capture["score"]["metrics"]["exact_exploitability_chips"] < 0
            ):
                raise ArithmeticError("negative restricted-game NashConv/2")
            target = output / f"path{index:02d}"
            target.mkdir(parents=True, exist_ok=False)
            metadata = dict(
                game=game,
                arm="signed_exact_turn_late_linear_10m_40m",
                seed=0,
                readout="late_window_linear_average",
                source_path_index=item["path_index"],
                prefix_work=10_117_956,
                final_work=40_205_562,
                source_fingerprint=fingerprint,
            )
            receipt = write_snapshot(
                target / "policy.json.gz", scoring.partition, policy, metadata
            )
            peak = rss_bytes()
            if peak >= MAX_RSS:
                raise MemoryError("strict late-window RSS cap reached")
            row = dict(
                index=index,
                game=game,
                seed=0,
                source_path_index=item["path_index"],
                actual_node_work=40_205_562,
                control_policy_sha256=item["control_policy_sha256"],
                control_score=old_capture["score"],
                candidate=dict(
                    file=f"path{index:02d}/policy.json.gz",
                    metadata=metadata,
                    receipt=receipt,
                    score=candidate_score,
                ),
                suffix_support=support,
                recall_violations=summary["recall_violations"],
                candidate_table_bytes=2
                * 8
                * len(scoring.partition.keys)
                * scoring.partition.legal.shape[1],
                peak_rss_bytes=peak,
                elapsed_seconds=time.perf_counter() - started,
            )
            save(output / f"game{index:02d}.json", row)
            rows.append(row)
        deadline.check()
        save(
            output / "result.json",
            dict(
                status="completed",
                head=head,
                source_fingerprint=fingerprint,
                rows=rows,
                seconds=time.perf_counter() - started,
                peak_rss_bytes=max(row["peak_rss_bytes"] for row in rows),
                no_new_training=True,
                no_reference_output=True,
            ),
        )
    except BaseException as error:
        save(
            output / "failure.json",
            dict(
                status="failed_retained",
                head=head,
                source_fingerprint=fingerprint,
                completed_games=len(rows),
                error=dict(type=type(error).__name__, reason=str(error)),
                seconds=time.perf_counter() - started,
            ),
        )
        raise
