"""Strict, prospectively fixed medium fixed-opponent compute admissions."""

import math
from typing import Any

from medium_fixed_opponent_transfer.plan import MAX_RSS, PROFILE_WORK, paths

PROFILE_CAP = 900
OWN_CAP = 7_200
WORKER_ORDER = (0, 2, 1, 3, 4, 6, 5, 7)


def own_forecast(record: dict[str, Any]) -> dict[str, Any]:
    """Use all twenty-four 5m profiles and the slower four-path worker sum."""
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
        spec = specs[WORKER_ORDER[index % count]]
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
    worker_sums = [
        sum(maxima[spec] for spec in WORKER_ORDER[slot::2]) for slot in (0, 1)
    ]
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
