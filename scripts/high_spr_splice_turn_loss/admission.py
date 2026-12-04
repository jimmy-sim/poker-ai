"""Data-only conservative admission for the one PR #152 replay."""

import json
import math
import os
import time
from pathlib import Path
from typing import Any

from high_spr_splice_turn_loss.gate import (
    PROOF,
    SOURCE,
    clean_head,
    require_stage,
    source_fingerprint,
)
from high_spr_splice_turn_loss.plan import (
    CAP_SECONDS,
    FORECAST_SECONDS,
    PRIOR_WHOLE_SECONDS,
)

PRIOR_EXIT = Path("results/known-high-spr-dcfr-linear-average/report/report-exit.json")


def _save(path: Path, record: dict[str, Any]) -> None:
    with path.open("x") as stream:
        json.dump(record, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())


def run(root: Path, output: Path) -> None:
    """Recompute the frozen strict bound from an authenticated prior clock."""
    head = clean_head(root)
    source = source_fingerprint(root)
    require_stage(root, SOURCE, "source_qualified", source)
    require_stage(root, PROOF, "proved", source)
    if output.exists():
        raise FileExistsError("retain any prior PR152 admission attempt")
    output.mkdir(parents=True)
    started = time.perf_counter()
    prior = json.loads((root / PRIOR_EXIT).read_bytes())
    elapsed = prior["elapsed_seconds"]
    bound = 2 * (elapsed + 120)
    if (
        prior["stage"] != "report"
        or prior["exit_code"] != 0
        or prior["timed_out"]
        or not math.isfinite(elapsed)
        or elapsed != PRIOR_WHOLE_SECONDS
        or bound != FORECAST_SECONDS
        or not bound < CAP_SECONDS
    ):
        raise ArithmeticError("frozen complete-report compute bound rejected")
    _save(
        output / "result.json",
        dict(
            status="admitted",
            head=head,
            source_fingerprint=source,
            prior_whole_seconds=elapsed,
            strict_bound_seconds=bound,
            whole_cap_seconds=CAP_SECONDS,
            prior_exit=str(PRIOR_EXIT),
            real_policy_opened=False,
            seconds=time.perf_counter() - started,
        ),
    )
