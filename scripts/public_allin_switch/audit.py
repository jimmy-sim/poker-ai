"""Post-publication, comparison-only OpenSpiel audit of public all-in switch.

This script never exports a reference action or strategy into construction.
The independent native solver returns only scalar values and best-response roots.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import signal
import subprocess
import time
from pathlib import Path
from typing import Any

from river_generalization.native import installed_reference
from saved_policy_capability.spot import SPOTS

from poker_ai.solver_validation.matched_array_reference import ScalarReference

from .evaluate import (
    TOLERANCE,
    exact_return_and_switch_reach,
    fixed_opponent_policy,
    load_spot,
)
from .policy import STYLES
from .run import OWN_CAP, guard, metadata, write_new


def published_own(root: Path, path: Path) -> dict[str, Any]:
    """Reject an uncommitted or locally altered outcome before reference use."""
    relative = path.relative_to(root).as_posix()
    committed = subprocess.check_output(["git", "show", f"HEAD:{relative}"], cwd=root)
    raw = path.read_bytes()
    if raw != committed:
        raise ArithmeticError("own evidence differs from the published commit")
    record: dict[str, Any] = json.loads(raw)
    if record["schema"] != "public-allin-own-v1":
        raise ArithmeticError("published own evidence schema changed")
    return record


def audit(root: Path, own_dir: Path, output: Path, started: float) -> None:
    runtime = installed_reference()
    for name in SPOTS:
        guard(started, OWN_CAP)
        own_path = own_dir / f"{name}.json"
        own = published_own(root, own_path)
        if own["spot"] != name:
            raise ArithmeticError("published own spot order changed")
        matrix, dcfr, signed, hybrid, selected = load_spot(root, name)
        if (
            own["candidate_sha256"] != SPOTS[name].candidate_sha256
            or own["signed_sha256"] != SPOTS[name].control_sha256
        ):
            raise ArithmeticError("own policy bytes differ from audited source")
        native = ScalarReference(matrix)
        dense = matrix.dense_exact(hybrid)
        native_value = native.value(dense)
        native_exploitability = (
            native.response_value(dense, 0) + native.response_value(dense, 1)
        ) / 2
        errors = [abs(native_exploitability - own["exploitability_chips"]["hybrid"])]
        rows: dict[str, Any] = {}
        for style in STYLES:
            policy = fixed_opponent_policy(matrix.source, hybrid, style)
            own_root, own_reach = exact_return_and_switch_reach(
                matrix.source, policy, selected
            )
            native_root = -native.value(matrix.dense_exact(policy))
            original = own["cells"][style]
            errors.extend(
                (
                    abs(native_root - own_root),
                    abs(native_root - original["hybrid_chips"]),
                    abs(own_reach - original["switched_decision_visits"]),
                )
            )
            rows[style] = {
                "native_hybrid_chips": native_root,
                "own_hybrid_chips": original["hybrid_chips"],
                "switch_reach": own_reach,
            }
        error = max(errors)
        if not math.isfinite(error) or error > TOLERANCE:
            raise ArithmeticError("comparison-only scalar audit exceeded 1e-9 chip")
        record = {
            "schema": "public-allin-audit-v1",
            "spot": name,
            "own_sha256": hashlib.sha256(own_path.read_bytes()).hexdigest(),
            "native_hybrid_value_seat_zero_chips": native_value,
            "native_hybrid_exploitability_chips": native_exploitability,
            "reference": runtime,
            "maximum_error_chips": error,
            "cells": rows,
            "metadata": metadata(root, started),
        }
        guard(started, OWN_CAP)
        write_new(output / f"{name}.json", record)
        print(
            json.dumps({"spot": name, "maximum_error_chips": error}, sort_keys=True),
            flush=True,
        )
        del matrix, native, dcfr, signed


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--own-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = Path.cwd()
    own_dir = args.own_dir.resolve()
    output = args.output.resolve()
    if not own_dir.is_relative_to(root) or not output.is_relative_to(root):
        raise ValueError("audit inputs/outputs must be under repository root")
    if any((output / f"{name}.json").exists() for name in SPOTS):
        raise FileExistsError("audit already started; retain prior attempt")
    signal.signal(
        signal.SIGALRM,
        lambda *_: (_ for _ in ()).throw(TimeoutError("900-second audit cap")),
    )
    signal.setitimer(signal.ITIMER_REAL, OWN_CAP)
    started = time.monotonic()
    try:
        audit(root, own_dir, output, started)
        guard(started, OWN_CAP)
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)


if __name__ == "__main__":
    main()
