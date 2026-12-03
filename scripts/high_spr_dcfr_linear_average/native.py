"""Comparison-only independent scalar audit after published own evidence."""

import json
import math
import os
import time
from pathlib import Path
from typing import Any

from river_generalization.native import installed_reference
from study_high_spr_dcfr_linear_average import rss_bytes, save

from high_spr_dcfr_linear_average.capture import replay_path
from high_spr_dcfr_linear_average.forecast import audit_forecast
from high_spr_dcfr_linear_average.gate import (
    AUDIT_ADMISSION,
    OWN,
    clean_head,
    require_archive,
    require_own,
    source_fingerprint,
)
from high_spr_dcfr_linear_average.plan import LABELS, MAX_RSS, context, paths
from poker_ai.postflop.controlled_checkpoints import pack_policy, read_snapshot
from poker_ai.postflop.learning_training import score_data
from poker_ai.postflop.range_reply import compare as own_compare
from poker_ai.postflop.river_study import Deadline
from poker_ai.solver_validation.matched_array_reference import ScalarReference, compare


def _prior_clock(root: Path) -> float:
    """Bind the rounded planning clock to the authenticated prior exit."""
    record = json.loads(
        (
            root / "results/dcfr-high-spr-80m-new-physical/native/audit-exit.json"
        ).read_bytes()
    )
    if record["exit_code"] != 0 or record["whole_cap_seconds"] != 900:
        raise ArithmeticError("prior comparison-only audit clock invalid")
    return round(float(record["elapsed_seconds"]), 9)


def admit_audit(root: Path, output: Path) -> None:
    """Recompute and publish the frozen audit bound without calling reference."""
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    require_own(root, fingerprint)
    decision = audit_forecast(_prior_clock(root))
    output.mkdir(parents=True, exist_ok=False)
    save(output / "decision.json", decision)
    save(
        output / "receipt.json",
        dict(head=head, source_fingerprint=fingerprint, status=decision["status"]),
    )
    if decision["status"] != "admitted":
        raise ArithmeticError("conservative eight-case audit forecast rejected")


def audit(root: Path, output: Path) -> None:
    """Audit eight saved candidate scalars; never pass reference data to training."""
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    require_own(root, fingerprint)
    require_archive(root, root / AUDIT_ADMISSION, "admitted", fingerprint)
    decision = json.loads((root / AUDIT_ADMISSION / "decision.json").read_bytes())
    if decision != audit_forecast(_prior_clock(root)):
        raise ArithmeticError("published reference forecast changed")
    deadline = Deadline(780)
    output.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    events = output / "events.jsonl"
    rows: list[dict[str, Any]] = []
    try:
        runtime = installed_reference()
        for spec in paths():
            deadline.check()
            scoring = context(root, spec.game)
            refs = ScalarReference(scoring.exact), ScalarReference(scoring.partition)
            folder = root / OWN / "study" / f"path{spec.index:02d}"
            saved = replay_path(scoring, folder)
            if (
                saved["path"]
                != dict(index=spec.index, game=spec.game, arm=spec.arm, seed=0)
                or saved["labels"] != list(LABELS)
                or len(saved["captures"]) != 4
            ):
                raise ArithmeticError("fixed candidate own path changed")
            for capture in saved["captures"]:
                deadline.check()
                meta = capture["metadata"]
                policy = read_snapshot(
                    folder / capture["file"],
                    scoring.partition,
                    capture["receipt"],
                    meta,
                )
                own = scoring.score(policy)
                if own_compare(score_data(scoring, own), capture["score"]) > 1e-9:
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
                    game=spec.game,
                    work_label=meta["work_label"],
                    readout=meta["readout"],
                    own_policy_sha256=capture["receipt"]["policy_sha256"],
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
                    raise MemoryError("strict eight-case audit RSS cap reached")
        if len(rows) != 8:
            raise ArithmeticError("eight fixed independent scalar checks missing")
        deadline.check()
        save(
            output / "result.json",
            dict(
                status="completed",
                head=head,
                source_fingerprint=fingerprint,
                runtime=runtime,
                whole_seconds=time.perf_counter() - started,
                peak_rss_bytes=rss_bytes(),
                rows=rows,
                maximum_error_chips=max(
                    row["native"]["maximum_error_chips"] for row in rows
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
                whole_seconds=time.perf_counter() - started,
                peak_rss_bytes=rss_bytes(),
                failure=dict(type=type(error).__name__, reason=str(error)),
            ),
        )
        raise
