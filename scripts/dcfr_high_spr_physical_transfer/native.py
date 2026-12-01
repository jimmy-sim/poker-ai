"""Data-only reference admission and independent scalar comparison."""

import json
import math
import os
import time
from pathlib import Path
from typing import Any

from river_generalization.gate import require_archive
from river_generalization.native import installed_reference
from study_dcfr_high_spr_physical_transfer import replay, rss_bytes, save

from dcfr_high_spr_physical_transfer.forecast import audit_forecast
from dcfr_high_spr_physical_transfer.gate import (
    AUDIT_ADMISSION,
    OWN,
    clean_head,
    require_own,
    source_fingerprint,
)
from dcfr_high_spr_physical_transfer.plan import (
    LABELS,
    MAX_RSS,
    context,
    contract,
    paths,
)
from poker_ai.postflop.controlled_checkpoints import pack_policy, read_snapshot
from poker_ai.postflop.learning_training import score_data
from poker_ai.postflop.range_reply import compare as own_compare
from poker_ai.postflop.river_study import Deadline
from poker_ai.solver_validation.matched_array_reference import ScalarReference, compare


def admit_audit(root: Path, output: Path) -> None:
    """Publish the pinned thirty-two-case clock forecast before OpenSpiel use."""
    contract(root)
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    require_own(root, fingerprint)
    output.mkdir(parents=True, exist_ok=False)
    decision = audit_forecast(root)
    save(output / "decision.json", decision)
    save(
        output / "receipt.json",
        dict(head=head, source_fingerprint=fingerprint, status=decision["status"]),
    )
    if decision["status"] != "admitted":
        raise ArithmeticError("conservative thirty-two-case native forecast rejected")


def audit(root: Path, output: Path) -> None:
    """Check all thirty-two own scores with pinned comparison-only OpenSpiel."""
    contract(root)
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    require_own(root, fingerprint)
    require_archive(root, root / AUDIT_ADMISSION, "admitted", fingerprint)
    decision = json.loads((root / AUDIT_ADMISSION / "decision.json").read_bytes())
    if decision != audit_forecast(root) or decision["status"] != "admitted":
        raise ArithmeticError("published native forecast changed")
    deadline = Deadline(780)
    output.mkdir(parents=True, exist_ok=False)
    events = output / "events.jsonl"
    started = time.perf_counter()
    rows: list[dict[str, Any]] = []
    try:
        runtime = installed_reference()
        for spec in paths():
            deadline.check()
            scoring = context(root, spec.game)
            refs = ScalarReference(scoring.exact), ScalarReference(scoring.partition)
            folder = root / OWN / "study" / f"path{spec.index:02d}"
            summary = replay(scoring, spec, folder)
            if (
                summary["path"]
                != dict(index=spec.index, game=spec.game, arm=spec.arm, seed=0)
                or summary["labels"] != list(LABELS)
                or len(summary["captures"]) != 4
            ):
                raise ArithmeticError("fixed 40m own path changed before audit")
            for saved in summary["captures"]:
                deadline.check()
                meta = saved["metadata"]
                if meta["work_label"] not in LABELS or meta["readout"] not in (
                    "current",
                    "linear_average",
                    "average",
                ):
                    raise ArithmeticError("unregistered high-SPR saved policy")
                policy = read_snapshot(
                    folder / saved["file"], scoring.partition, saved["receipt"], meta
                )
                own = scoring.score(policy)
                if own_compare(score_data(scoring, own), saved["score"]) > 1e-9:
                    raise ArithmeticError("own score changed before reference audit")
                detail = dict(
                    policy=pack_policy(scoring.partition, policy),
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
                native = compare(scoring, refs, detail)
                if (
                    not math.isfinite(native["maximum_error_chips"])
                    or native["maximum_error_chips"] >= 1e-9
                ):
                    raise ArithmeticError("strict independent scalar tolerance failed")
                row = dict(
                    path_index=spec.index,
                    game=spec.game,
                    arm=spec.arm,
                    seed=0,
                    work_label=meta["work_label"],
                    readout=meta["readout"],
                    own_policy_sha256=saved["receipt"]["policy_sha256"],
                    native=native,
                )
                with events.open("a") as stream:
                    stream.write(
                        json.dumps(row, sort_keys=True, allow_nan=False) + "\n"
                    )
                    stream.flush()
                    os.fsync(stream.fileno())
                rows.append(row)
                if rss_bytes() >= MAX_RSS:
                    raise MemoryError("strict independent-audit RSS cap reached")
        if len(rows) != 32:
            raise ArithmeticError("thirty-two fixed independent scalar checks missing")
        deadline.check()
        save(
            output / "result.json",
            dict(
                status="completed",
                head=head,
                source_fingerprint=fingerprint,
                runtime=runtime,
                seconds=time.perf_counter() - started,
                peak_rss_bytes=rss_bytes(),
                rows=rows,
                maximum_error_chips=max(
                    r["native"]["maximum_error_chips"] for r in rows
                ),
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
                seconds=time.perf_counter() - started,
                peak_rss_bytes=rss_bytes(),
                failure=dict(type=type(error).__name__, reason=str(error)),
            ),
        )
        raise
