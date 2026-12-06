"""Read-only exact attribution of PR167's known all-in pressure tradeoff.

Use only after the prospective issue #168 source and admission gates. Seat-1
values are net chips per original weighted root deal; one initial pot is 36.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
import resource
import signal
import subprocess
import time
from pathlib import Path
from typing import Any, cast

from exact_dry_b_full_uniform import decompose
from public_allin_switch.evaluate import (
    checked_game,
    fixed_opponent_policy,
    load_spot,
)

SPOTS = ("dry-b", "wet-b")
RAW_SHA256 = {
    "dry-b": "5cff62e7eeafd079be80acf8e13f91f4f601487a0c84ea70884c616ff815027b",
    "wet-b": "710bdb6ef92a408403f710b6c4c043ddabd18f1668be7db79f319d56c117233c",
}
RSS_CAP = 1_500_000_000
PROFILE_CAP = 120.0
OWN_CAP = 900.0
AUDIT_CAP = 120.0
TOLERANCE = 1e-9


def peak_rss() -> int:
    """Peak resident bytes, normalized for macOS/Linux."""
    value = int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    return value * 1024 if platform.system() == "Linux" else value


def guard(started: float, cap: float) -> None:
    """Enforce the prospectively fixed whole-process cap."""
    if time.monotonic() - started >= cap:
        raise TimeoutError("fixed whole-process time cap reached")
    if peak_rss() >= RSS_CAP:
        raise MemoryError("fixed RSS cap reached")


def write_new(path: Path, record: dict[str, Any]) -> None:
    """Never silently replace a prior scientific or audit attempt."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x") as stream:
        json.dump(record, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")


def metadata(root: Path, started: float) -> dict[str, Any]:
    return {
        "source_commit": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=root, text=True
        ).strip(),
        "dirty": bool(
            subprocess.check_output(
                ["git", "status", "--porcelain"], cwd=root, text=True
            ).strip()
        ),
        "lock_sha256": hashlib.sha256((root / "uv.lock").read_bytes()).hexdigest(),
        "python": platform.python_version(),
        "runtime_seconds": time.monotonic() - started,
        "peak_rss_bytes": peak_rss(),
    }


def published(root: Path, name: str) -> dict[str, Any]:
    """Authenticate immutable PR167 own bytes and required pressure scalars."""
    path = root / "results/public-allin-switch/own" / f"{name}.json"
    content = path.read_bytes()
    if hashlib.sha256(content).hexdigest() != RAW_SHA256[name]:
        raise ArithmeticError("PR167 published raw bytes changed")
    record = json.loads(content)
    if record["schema"] != "public-allin-own-v1" or record["spot"] != name:
        raise ArithmeticError("PR167 published raw identity changed")
    return cast(dict[str, Any], record)


def rank_rows(rows: list[dict[str, Any]]) -> dict[str, list[int]]:
    """Predeclared absolute/favorable/unfavorable row ranks, index tie-break."""
    nonzero = [row for row in rows if row["component_chips"] != 0]
    return {
        "absolute_top_ten": [
            row["info"]
            for row in sorted(
                nonzero, key=lambda row: (-abs(row["component_chips"]), row["info"])
            )[:10]
        ],
        "favorable_top_five": [
            row["info"]
            for row in sorted(
                (row for row in nonzero if row["component_chips"] > 0),
                key=lambda row: (-row["component_chips"], row["info"]),
            )[:5]
        ],
        "unfavorable_top_five": [
            row["info"]
            for row in sorted(
                (row for row in nonzero if row["component_chips"] < 0),
                key=lambda row: (row["component_chips"], row["info"]),
            )[:5]
        ],
    }


def calculate_spot(root: Path, name: str) -> dict[str, Any]:
    """Reuse qualified exact tree identity; cross-check immutable PR167 roots."""
    prior = published(root, name)
    matrix, d_rows, s_rows, hybrid, selected = load_spot(root, name)
    tree = matrix.source
    checked_game(tree)
    d = tuple(d_rows[key][1] for key in tree.keys)
    s = tuple(s_rows[key][1] for key in tree.keys)
    h_pressure = fixed_opponent_policy(tree, hybrid, "pressure")
    d_pressure = fixed_opponent_policy(tree, d, "pressure")
    result = decompose(tree, h_pressure, d_pressure, require_pr161=False)
    expected = prior["cells"]["pressure"]
    for key, actual in (
        ("hybrid_chips", result["candidate_chips"]),
        ("dcfr_chips", result["signed_chips"]),
        ("hybrid_minus_dcfr_chips", result["difference_chips"]),
    ):
        if abs(float(expected[key]) - actual) > TOLERANCE:
            raise ArithmeticError(f"PR167 published {name} {key} disagrees")
    for row in result["rows"]:
        info = row["info"]
        row["hybrid_probabilities"] = row.pop("candidate_probabilities")
        row["dcfr_probabilities"] = row.pop("signed_probabilities")
        row["signed_probabilities"] = s[info]
        row["opponent_public_stack"] = (
            tree.states[tree.representatives[info]].dealer.observe(1).stacks[0]
        )
        row["own_public_stack"] = (
            tree.states[tree.representatives[info]].dealer.observe(1).stacks[1]
        )
        row["selected_signed_row"] = selected[info]
        row["component_initial_pots"] = row["component_chips"] / 36
    result["hybrid_chips"] = result.pop("candidate_chips")
    result["dcfr_chips"] = result.pop("signed_chips")
    result["hybrid_minus_dcfr_chips"] = result.pop("difference_chips")
    result["hybrid_minus_dcfr_initial_pots"] = result.pop("difference_initial_pots")
    result["ranking"] = rank_rows(result["rows"])
    result["favorable_chips"] = math.fsum(
        row["component_chips"] for row in result["rows"] if row["component_chips"] > 0
    )
    result["unfavorable_chips"] = math.fsum(
        row["component_chips"] for row in result["rows"] if row["component_chips"] < 0
    )
    result["spot"] = name
    result["published_raw_sha256"] = RAW_SHA256[name]
    result["reference_convention"] = "H reach, D continuation, fixed pressure seat 0"
    return result


def profile(root: Path, output: Path, started: float) -> None:
    records = []
    for name in SPOTS:
        before = time.monotonic()
        published(root, name)
        matrix, _, _, _, selected = load_spot(root, name)
        guard(started, PROFILE_CAP)
        records.append(
            {
                "spot": name,
                "load_seconds": time.monotonic() - before,
                "nodes": len(matrix.source.states),
                "information_rows": len(matrix.source.keys),
                "selected_rows": sum(selected),
            }
        )
        del matrix
    write_new(
        output,
        {
            "schema": "wet-b-tradeoff-profile-v1",
            "spots": records,
            "metadata": metadata(root, started),
        },
    )


def admit(root: Path, profile_path: Path, output: Path, started: float) -> None:
    profile_record = json.loads(profile_path.read_bytes())
    if profile_record["schema"] != "wet-b-tradeoff-profile-v1" or [
        x["spot"] for x in profile_record["spots"]
    ] != list(SPOTS):
        raise ArithmeticError("complete fixed score-blind profile absent")
    loaded = math.fsum(float(x["load_seconds"]) for x in profile_record["spots"])
    forecast = 2 * (loaded + 2 * 120) + 120
    passed = (
        forecast < OWN_CAP
        and float(profile_record["metadata"]["runtime_seconds"]) < PROFILE_CAP
        and int(profile_record["metadata"]["peak_rss_bytes"]) < RSS_CAP
    )
    write_new(
        output,
        {
            "schema": "wet-b-tradeoff-admission-v1",
            "admitted": passed,
            "forecast_seconds": forecast,
            "own_cap_seconds": OWN_CAP,
            "rss_cap_bytes": RSS_CAP,
            "profile_sha256": hashlib.sha256(profile_path.read_bytes()).hexdigest(),
            "metadata": metadata(root, started),
        },
    )
    if not passed:
        raise ArithmeticError("fixed conservative admission failed")


def own(root: Path, admission_path: Path, output: Path, started: float) -> None:
    admission = json.loads(admission_path.read_bytes())
    if (
        admission["schema"] != "wet-b-tradeoff-admission-v1"
        or not admission["admitted"]
    ):
        raise ArithmeticError("published admission absent or failed")
    if (
        hashlib.sha256(
            (root / "results/wet-b-allin-tradeoff/admission.json").read_bytes()
        ).hexdigest()
        != hashlib.sha256(admission_path.read_bytes()).hexdigest()
    ):
        raise ArithmeticError("admission is not published archive")
    if any((output / f"{name}.json").exists() for name in SPOTS):
        raise FileExistsError("own outcome already exists")
    for name in SPOTS:
        guard(started, OWN_CAP)
        record = calculate_spot(root, name)
        guard(started, OWN_CAP)
        record["schema"] = "wet-b-tradeoff-own-v1"
        record["metadata"] = metadata(root, started)
        write_new(output / f"{name}.json", record)


def audit(root: Path, output: Path, started: float) -> None:
    """Read-only arithmetic audit after own publication, without a new solver."""
    records = []
    for name in SPOTS:
        path = root / "results/wet-b-allin-tradeoff/own" / f"{name}.json"
        record = json.loads(path.read_bytes())
        if record["schema"] != "wet-b-tradeoff-own-v1":
            raise ArithmeticError("own archive absent")
        prior = published(root, name)["cells"]["pressure"]
        rows = record["rows"]
        components = math.fsum(float(row["component_chips"]) for row in rows)
        turn = math.fsum(
            float(row["component_chips"]) for row in rows if row["street"] == "turn"
        )
        river = math.fsum(
            float(row["component_chips"]) for row in rows if row["street"] == "river"
        )
        expected = float(prior["hybrid_minus_dcfr_chips"])
        if max(abs(components - expected), abs(turn + river - expected)) > TOLERANCE:
            raise ArithmeticError("independent row arithmetic fails")
        records.append(
            {
                "spot": name,
                "own_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "sum_chips": components,
                "turn_chips": turn,
                "river_chips": river,
                "published_difference_chips": expected,
            }
        )
        guard(started, AUDIT_CAP)
    write_new(
        output,
        {
            "schema": "wet-b-tradeoff-audit-v1",
            "spots": records,
            "metadata": metadata(root, started),
        },
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("profile", "admit", "own", "audit"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--input", type=Path)
    args = parser.parse_args()
    if args.stage in ("admit", "own") and args.input is None:
        parser.error("admit/own require --input")
    if args.stage != "own" and args.output.exists():
        raise FileExistsError(args.output)
    cap = (
        PROFILE_CAP
        if args.stage == "profile"
        else AUDIT_CAP
        if args.stage == "audit"
        else OWN_CAP
    )
    signal.signal(
        signal.SIGALRM,
        lambda *_: (_ for _ in ()).throw(TimeoutError("fixed wall alarm")),
    )
    signal.setitimer(signal.ITIMER_REAL, cap)
    started = time.monotonic()
    try:
        root = Path.cwd()
        if args.stage == "profile":
            profile(root, args.output, started)
        elif args.stage == "admit":
            assert args.input is not None
            admit(root, args.input, args.output, started)
        elif args.stage == "own":
            assert args.input is not None
            own(root, args.input, args.output, started)
        else:
            audit(root, args.output, started)
        guard(started, cap)
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)


if __name__ == "__main__":
    main()
