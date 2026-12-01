"""Strict, prospectively fixed high-SPR 80m compute admissions."""

import json
import math
from pathlib import Path
from typing import Any

from dcfr_high_spr_80m.plan import MAX_RSS, PROFILE_WORK, contract, digest, paths

PROFILE_CAP = 900
OWN_CAP = 7_200
NATIVE_CAP = 900
PRIOR_AUDIT_CLOCK = Path(
    "results/known-turn-collision-medium-transfer/native/job-state.json"
)
PRIOR_AUDIT_CLOCK_SHA256 = (
    "f13d2bc709aeca1b8de8c36cc558c3d0e120537bbf88bab2971e7d84a7a44ac6"
)


def own_forecast(record: dict[str, Any]) -> dict[str, Any]:
    """Use all twenty-four 5m profiles and the slower four-path 80m worker sum."""
    specs = paths()
    count = len(specs)
    assignments = [list(range(0, count * 3, 2)), list(range(1, count * 3, 2))]
    if (
        record.get("status") != "completed"
        or record.get("worker_count") != 2
        or record.get("assignments") != assignments
        or type(record.get("seconds")) not in (int, float)
        or not 0 < record["seconds"] < PROFILE_CAP
    ):
        raise ArithmeticError("complete capped twenty-four-path profile required")
    rows = []
    for worker in record["workers"]:
        done = [message for message in worker["messages"] if message["kind"] == "done"]
        if len(done) != 1 or worker["exitcode"] != 0:
            raise ArithmeticError("profile worker incomplete")
        rows.extend(done[0]["summary"]["summaries"])
    if len(rows) != count * 3 or {row["index"] for row in rows} != set(
        range(count * 3)
    ):
        raise ArithmeticError("fixed profile paths missing or duplicated")
    by_path: list[list[float]] = [[] for _ in specs]
    for row in rows:
        index = row["index"]
        spec = specs[index % count]
        seconds, work, rss = (
            row["whole_path_seconds"],
            row["final_work"],
            row["worker_peak_rss_bytes"],
        )
        if (
            row["repeat"] != index // count
            or row["path"]
            != dict(index=spec.index, game=spec.game, arm=spec.arm, seed=0)
            or row["captures"] != 2
            or type(work) is not int
            or work < PROFILE_WORK
            or type(seconds) not in (int, float)
            or not math.isfinite(seconds)
            or seconds <= 0
            or type(rss) is not int
            or not 0 < rss < MAX_RSS
        ):
            raise ArithmeticError("profile path work, identity, time or memory changed")
        by_path[spec.index].append(seconds * 80_000_000 / work)
    if any(len(repeats) != 3 for repeats in by_path):
        raise ArithmeticError("three complete repeats per fixed path required")
    maxima = [max(repeats) for repeats in by_path]
    worker_sums = [sum(maxima[::2]), sum(maxima[1::2])]
    t = max(worker_sums)
    bound = 2 * (t + 600)
    return dict(
        status="admitted" if bound < OWN_CAP else "rejected",
        per_path_scaled_max_seconds=maxima,
        worker_sums_seconds=worker_sums,
        T_seconds=t,
        strict_bound_seconds=bound,
        own_cap_seconds=OWN_CAP,
        profile_paths=count * 3,
        reserve_and_setup_seconds=600,
    )


def audit_forecast(root: Path) -> dict[str, Any]:
    """Scale the pinned 48-case OpenSpiel clock to all thirty-two scalars."""
    contract(root)
    if digest(root / PRIOR_AUDIT_CLOCK) != PRIOR_AUDIT_CLOCK_SHA256:
        raise ArithmeticError("pinned 48-case reference clock bytes changed")
    clock: dict[str, Any] = json.loads((root / PRIOR_AUDIT_CLOCK).read_bytes())
    seconds = clock["observed_wall_seconds"]
    if (
        clock["status"] != "passed"
        or seconds != 383.04340299998876
        or not math.isfinite(seconds)
    ):
        raise ArithmeticError("pinned 48-case reference clock changed")
    scaled_millis = math.ceil(seconds * 32 / 48 * 1000)
    scaled = scaled_millis / 1000
    bound = (2 * scaled_millis + 120_000) / 1000
    return dict(
        status="admitted" if bound < NATIVE_CAP else "rejected",
        prior_48_case_seconds=seconds,
        scaled_32_case_ceil_millis_seconds=scaled,
        strict_bound_seconds=bound,
        native_cap_seconds=NATIVE_CAP,
        reserve_within_cap_seconds=120,
        cases=32,
    )
