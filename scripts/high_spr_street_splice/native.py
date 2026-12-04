"""Comparison-only independent scalar audit after all own bytes are public."""

import json
import math
import time
from pathlib import Path
from typing import Any

from high_spr_dcfr_linear_average.plan import context
from high_spr_river_loss_redistribution.plan import GAMES
from river_generalization.native import installed_reference

from high_spr_street_splice.gate import (
    AUDIT_ADMISSION,
    OWN,
    clean_head,
    require_stage,
    source_fingerprint,
)
from high_spr_street_splice.own import _event, _rss_bytes, _save
from high_spr_street_splice.plan import MAX_RSS_BYTES, RUN_CAP_SECONDS, WORK_LABELS
from poker_ai.postflop.controlled_checkpoints import pack_policy, read_snapshot
from poker_ai.postflop.learning_training import score_data
from poker_ai.postflop.range_reply import compare as own_compare
from poker_ai.postflop.river_study import Deadline
from poker_ai.solver_validation.matched_array_reference import ScalarReference, compare


def audit(root: Path, output: Path) -> None:
    """Check four published composite scores once against pinned OpenSpiel."""
    started = time.perf_counter()
    head = clean_head(root)
    source = source_fingerprint(root)
    require_stage(root, OWN, "own_published", source)
    require_stage(root, AUDIT_ADMISSION, "admitted", source)
    if output.exists():
        raise FileExistsError("retain prior PR151 reference audit")
    output.mkdir(parents=True)
    _save(
        output / "started.json",
        dict(status="started", head=head, source_fingerprint=source),
    )
    rows: list[dict[str, Any]] = []
    deadline = Deadline(RUN_CAP_SECONDS - 120)
    try:
        runtime = installed_reference()
        own: dict[str, Any] = json.loads((root / OWN / "result.json").read_bytes())
        expected = [(game, work) for game in GAMES for work in WORK_LABELS]
        if (
            own["status"] != "completed"
            or [(x["game"], x["work_label"]) for x in own["rows"]] != expected
        ):
            raise ArithmeticError("published four-own grid changed")
        for saved in own["rows"]:
            deadline.check()
            scoring = context(root, saved["game"])
            policy = read_snapshot(
                root / OWN / saved["policy_file"],
                scoring.exact,
                saved["policy_receipt"],
                saved["policy_metadata"],
            )
            score = scoring.score(policy)
            if own_compare(score_data(scoring, score), saved["score"]) >= 1e-9:
                raise ArithmeticError("own composite score changed before audit")
            detail = dict(
                policy=pack_policy(scoring.exact, policy),
                metrics=score.metrics,
                responses=score.responses,
                replies=[
                    {
                        name: pack_policy(scoring.exact, reply)
                        for name, reply in group.items()
                    }
                    for group in score.replies
                ],
            )
            refs = ScalarReference(scoring.exact), ScalarReference(scoring.partition)
            native = compare(scoring, refs, detail)
            error = native["maximum_error_chips"]
            if not math.isfinite(error) or error >= 1e-9:
                raise ArithmeticError("PR151 independent scalar gate failed")
            row = dict(
                game=saved["game"],
                work_label=saved["work_label"],
                own_policy_sha256=saved["policy_receipt"]["policy_sha256"],
                native=native,
                peak_rss_bytes=_rss_bytes(),
            )
            _event(output / "events.jsonl", dict(kind="case", row=row))
            rows.append(row)
            if _rss_bytes() >= MAX_RSS_BYTES:
                raise MemoryError("PR151 reference RSS cap reached")
        elapsed = time.perf_counter() - started
        if (
            len(rows) != 4
            or elapsed >= RUN_CAP_SECONDS
            or _rss_bytes() >= MAX_RSS_BYTES
        ):
            raise ArithmeticError("PR151 reference grid or cap failed")
        _save(
            output / "result.json",
            dict(
                status="completed",
                head=head,
                source_fingerprint=source,
                seconds=elapsed,
                reference_runtime=runtime,
                peak_rss_bytes=_rss_bytes(),
                rows=rows,
                maximum_error_chips=max(
                    x["native"]["maximum_error_chips"] for x in rows
                ),
            ),
        )
    except BaseException as error:
        _save(
            output / "failure.json",
            dict(
                status="failed_retained",
                head=head,
                source_fingerprint=source,
                completed_rows=len(rows),
                seconds=time.perf_counter() - started,
                error_type=type(error).__name__,
                error=str(error),
            ),
        )
        raise
