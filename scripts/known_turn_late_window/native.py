"""Comparison-only four-policy OpenSpiel scalar audit after own publication."""

import json
import math
import os
import time
from pathlib import Path
from typing import Any

from known_turn_clipped_transfer.native import save
from river_generalization.native import installed_reference

from known_turn_late_window.gate import (
    OWN,
    clean_head,
    require_audit_admission,
    source_fingerprint,
)
from known_turn_late_window.own import MAX_RSS, rss_bytes
from known_turn_late_window.plan import GAMES, context, contract
from poker_ai.postflop.controlled_checkpoints import pack_policy, read_snapshot
from poker_ai.postflop.learning_training import score_data
from poker_ai.postflop.range_reply import compare as own_compare
from poker_ai.postflop.river_study import Deadline
from poker_ai.solver_validation.matched_array_reference import ScalarReference, compare

TOLERANCE = 1e-9


def audit(root: Path, output: Path) -> None:
    """Verify four new policy scalars; never feed reference output to learning."""
    contract(root)
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    require_audit_admission(root, fingerprint)
    own: dict[str, Any] = json.loads((root / OWN / "result.json").read_bytes())
    if own["status"] != "completed" or len(own["rows"]) != 4:
        raise ArithmeticError("complete four-policy own evidence required")
    output.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    deadline = Deadline(780)
    rows: list[dict[str, Any]] = []
    try:
        runtime = installed_reference()
        for index, row in enumerate(own["rows"]):
            deadline.check()
            game = GAMES[index]
            if row["game"] != game:
                raise ArithmeticError("fixed own game order changed")
            scoring = context(root, game)
            capture = row["candidate"]
            policy = read_snapshot(
                root / OWN / capture["file"],
                scoring.partition,
                capture["receipt"],
                capture["metadata"],
            )
            calculated = scoring.score(policy)
            if (
                own_compare(score_data(scoring, calculated), capture["score"])
                > TOLERANCE
            ):
                raise ArithmeticError("own candidate scalar changed before reference")
            detail = dict(
                policy=pack_policy(scoring.partition, policy),
                metrics=calculated.metrics,
                responses=calculated.responses,
                replies=[
                    {
                        name: pack_policy(scoring.exact, reply)
                        for name, reply in group.items()
                    }
                    for group in calculated.replies
                ],
            )
            refs = ScalarReference(scoring.exact), ScalarReference(scoring.partition)
            native = compare(scoring, refs, detail)
            if (
                not math.isfinite(native["maximum_error_chips"])
                or native["maximum_error_chips"] > TOLERANCE
            ):
                raise ArithmeticError("fixed independent scalar tolerance failed")
            peak = rss_bytes()
            if peak >= MAX_RSS:
                raise MemoryError("strict native RSS cap reached")
            result = dict(
                index=index,
                game=game,
                own_policy_sha256=capture["receipt"]["policy_sha256"],
                native=native,
                peak_rss_bytes=peak,
            )
            with (output / "events.jsonl").open("a") as stream:
                stream.write(json.dumps(result, sort_keys=True, allow_nan=False) + "\n")
                stream.flush()
                os.fsync(stream.fileno())
            rows.append(result)
        deadline.check()
        save(
            output / "result.json",
            dict(
                status="completed",
                head=head,
                source_fingerprint=fingerprint,
                runtime=runtime,
                rows=rows,
                maximum_error_chips=max(
                    row["native"]["maximum_error_chips"] for row in rows
                ),
                seconds=time.perf_counter() - started,
                peak_rss_bytes=rss_bytes(),
                comparison_only=True,
            ),
        )
    except BaseException as error:
        save(
            output / "failure.json",
            dict(
                status="failed_retained",
                head=head,
                source_fingerprint=fingerprint,
                completed_rows=len(rows),
                error=dict(type=type(error).__name__, reason=str(error)),
                seconds=time.perf_counter() - started,
            ),
        )
        raise
