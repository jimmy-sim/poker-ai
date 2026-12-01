"""Conservative fixed-partition own and comparison-only audit admission."""

import json
import math
from pathlib import Path
from typing import Any

from known_turn_dcfr_80m.plan import MAX_RSS, contract, paths

PROFILE_CAP = 900
OWN_CAP = 7_200
NATIVE_CAP = 900
PRIOR_AUDIT_CLOCK = Path(
    "results/known-turn-collision-medium-transfer/native/job-state.json"
)


def ceil_millis(seconds: float) -> float:
    """Round a positive prior clock upward to whole milliseconds."""
    if not math.isfinite(seconds) or seconds <= 0:
        raise ArithmeticError("invalid positive prior clock")
    return math.ceil(seconds * 1_000) / 1_000


def own_forecast(record: dict[str, Any]) -> dict[str, Any]:
    """Use three repeats of every path and the slower fixed worker sum."""
    specs = paths()
    assignments = [list(range(0, 24, 2)), list(range(1, 24, 2))]
    if (
        record.get("status") != "completed"
        or record.get("worker_count") != 2
        or record.get("assignments") != assignments
        or type(record.get("seconds")) not in (int, float)
        or not 0 < record["seconds"] < PROFILE_CAP
    ):
        raise ArithmeticError("complete fixed 24-path profile required")
    rows = []
    for worker in record["workers"]:
        done = [message for message in worker["messages"] if message["kind"] == "done"]
        if len(done) != 1 or worker["exitcode"] != 0:
            raise ArithmeticError("profile worker incomplete")
        rows.extend(done[0]["summary"]["summaries"])
    if len(rows) != 24 or {row["index"] for row in rows} != set(range(24)):
        raise ArithmeticError("profile paths missing or duplicated")
    by_path: list[list[float]] = [[] for _ in specs]
    for row in rows:
        index = row["index"]
        spec = specs[index % len(specs)]
        seconds = row["whole_path_seconds"]
        work = row["final_work"]
        if (
            row["repeat"] != index // len(specs)
            or row["path"]
            != dict(index=spec.index, game=spec.game, arm=spec.arm, seed=0)
            or row["captures"] != 2
            or type(work) is not int
            or work != 5_058_978
            or type(seconds) not in (int, float)
            or not math.isfinite(seconds)
            or seconds <= 0
            or row["worker_peak_rss_bytes"] >= MAX_RSS
        ):
            raise ArithmeticError("profile path, work or memory changed")
        by_path[spec.index].append(seconds * 80_000_000 / work)
    if any(len(repeats) != 3 for repeats in by_path):
        raise ArithmeticError("three repeats per fixed path required")
    per_path_max = [max(repeats) for repeats in by_path]
    worker_sums = [sum(per_path_max[::2]), sum(per_path_max[1::2])]
    t = max(worker_sums)
    bound = 2 * (t + 600)
    return {
        "status": "admitted" if bound < OWN_CAP else "rejected",
        "per_path_scaled_max_seconds": per_path_max,
        "worker_sums_seconds": worker_sums,
        "T_seconds": t,
        "strict_bound_seconds": bound,
        "own_cap_seconds": OWN_CAP,
        "profile_paths": 24,
        "reserve_and_setup_seconds": 600,
    }


def audit_forecast(root: Path) -> dict[str, Any]:
    """Scale the pinned 48-case reference clock to 32 cases with slack."""
    contract(root)
    clock: dict[str, Any] = json.loads((root / PRIOR_AUDIT_CLOCK).read_bytes())
    seconds = clock["observed_wall_seconds"]
    if clock["status"] != "passed" or seconds != 383.04340299998876:
        raise ArithmeticError("pinned 48-case reference clock changed")
    scaled = ceil_millis(seconds * 32 / 48)
    bound = 2 * scaled + 120
    return {
        "status": "admitted" if bound < NATIVE_CAP else "rejected",
        "prior_48_case_seconds": seconds,
        "scaled_32_case_ceil_millis_seconds": scaled,
        "strict_bound_seconds": bound,
        "native_cap_seconds": NATIVE_CAP,
        "reserve_within_cap_seconds": 120,
        "cases": 32,
    }
