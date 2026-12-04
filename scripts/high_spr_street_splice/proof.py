"""One fictional-only proof of row selection and failure retention."""

import time
from pathlib import Path
from typing import Any

import numpy as np

from high_spr_street_splice.gate import (
    SOURCE,
    clean_head,
    require_stage,
    source_fingerprint,
)
from high_spr_street_splice.math import splice
from high_spr_street_splice.own import _save


def fictional() -> dict[str, Any]:
    """Check exact street copying and reject altered fictional parent mass."""
    turn = np.array([[0.2, 0.8], [0.3, 0.7], [0.6, 0.4]])
    river = np.array([[0.9, 0.1], [0.4, 0.6], [0.1, 0.9]])
    legal = np.ones((3, 2), dtype=np.float64)
    mask = np.array([False, True, True])
    result = splice(turn, river, legal, mask)
    if not np.array_equal(result, [[0.2, 0.8], [0.4, 0.6], [0.1, 0.9]]):
        raise ArithmeticError("fictional street copies differ")
    damaged = turn.copy()
    damaged[0] = [0.8, 0.8]
    try:
        splice(damaged, river, legal, mask)
    except ArithmeticError:
        rejected = True
    else:
        rejected = False
    if not rejected:
        raise ArithmeticError("fictional malformed row was accepted")
    return dict(
        status="proved",
        fictional_rows=3,
        turn_rows=1,
        river_rows=2,
        invalid_parent_rejected=True,
        real_policy_opened=False,
    )


def run(root: Path, output: Path) -> None:
    """Run once after source receipt; retain success or failure under 180s."""
    started = time.perf_counter()
    head = clean_head(root)
    source = source_fingerprint(root)
    require_stage(root, SOURCE, "source_qualified", source)
    if output.exists():
        raise FileExistsError("retain prior PR151 fictional proof")
    output.mkdir(parents=True)
    _save(
        output / "started.json",
        dict(status="started", head=head, source_fingerprint=source),
    )
    try:
        result = fictional()
        seconds = time.perf_counter() - started
        if seconds >= 180:
            raise TimeoutError("PR151 fictional proof cap reached")
        _save(
            output / "result.json",
            dict(**result, head=head, source_fingerprint=source, seconds=seconds),
        )
    except BaseException as error:
        _save(
            output / "failure.json",
            dict(
                status="failed_retained",
                head=head,
                source_fingerprint=source,
                seconds=time.perf_counter() - started,
                error_type=type(error).__name__,
                error=str(error),
            ),
        )
        raise
