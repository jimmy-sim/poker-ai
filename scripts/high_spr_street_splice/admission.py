"""Separate data-only own and audit compute admissions from pinned clocks."""

import json
import math
import time
from pathlib import Path
from typing import Any

from high_spr_street_splice.gate import (
    OWN,
    PROOF,
    SOURCE,
    clean_head,
    require_stage,
    source_fingerprint,
)
from high_spr_street_splice.own import _save
from high_spr_street_splice.plan import RUN_CAP_SECONDS, require_inputs

OWN_CLOCK = 128.00564970896812
AUDIT_CLOCK = 124.24516566700186


def forecast(root: Path, mode: str) -> dict[str, Any]:
    """Recompute unchanged strict conservative bounds without policy access."""
    require_inputs(root)
    if mode == "own":
        record = json.loads(
            (
                root
                / "results/known-high-spr-dcfr-linear-average/report/report-exit.json"
            ).read_bytes()
        )
        if record.get("elapsed_seconds") != OWN_CLOCK:
            raise ArithmeticError("prior complete report clock changed")
        bound = 2 * (OWN_CLOCK + 120)
        rule = "2*(PR149_16_case_whole_seconds+120)<900"
    elif mode == "audit":
        record = json.loads(
            (
                root / "results/dcfr-high-spr-80m-new-physical/native/audit-exit.json"
            ).read_bytes()
        )
        if record.get("elapsed_seconds") != AUDIT_CLOCK:
            raise ArithmeticError("prior 32-case reference clock changed")
        scaled = math.ceil(AUDIT_CLOCK * 8 / 32 * 1000) / 1000
        bound = 2 * (scaled + 120)
        if bound != 302.124:
            raise ArithmeticError("prospective eight-equivalent bound changed")
        rule = "2*(ceil_millis(PR144_32_case_seconds*8/32)+120)<900"
    else:
        raise ValueError("unknown PR151 admission stage")
    if record.get("exit_code") != 0 or record.get("timed_out"):
        raise ArithmeticError("pinned predecessor job did not pass")
    return dict(
        status="admitted" if bound < RUN_CAP_SECONDS else "rejected",
        mode=mode,
        strict_bound_seconds=bound,
        whole_cap_seconds=RUN_CAP_SECONDS,
        rule=rule,
        prior_elapsed_seconds=record["elapsed_seconds"],
    )


def run(root: Path, output: Path, mode: str) -> None:
    """Retain one separate admission decision after its predecessor gate."""
    started = time.perf_counter()
    head = clean_head(root)
    source = source_fingerprint(root)
    stages = [(SOURCE, "source_qualified"), (PROOF, "proved")]
    if mode == "audit":
        stages.append((OWN, "own_published"))
    elif mode != "own":
        raise ValueError("unknown PR151 admission mode")
    for stage, status in stages:
        require_stage(root, stage, status, source)
    if output.exists():
        raise FileExistsError("retain prior PR151 admission")
    output.mkdir(parents=True)
    _save(
        output / "started.json",
        dict(status="started", mode=mode, head=head, source_fingerprint=source),
    )
    try:
        result = forecast(root, mode)
        seconds = time.perf_counter() - started
        if seconds >= 180:
            raise TimeoutError("PR151 data-only admission cap reached")
        _save(
            output / "result.json",
            dict(**result, head=head, source_fingerprint=source, seconds=seconds),
        )
        if result["status"] != "admitted":
            raise ArithmeticError("PR151 conservative forecast rejected")
    except BaseException as error:
        _save(
            output / "failure.json",
            dict(
                status="failed_retained",
                mode=mode,
                head=head,
                source_fingerprint=source,
                seconds=time.perf_counter() - started,
                error_type=type(error).__name__,
                error=str(error),
            ),
        )
        raise
