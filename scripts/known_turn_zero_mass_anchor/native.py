"""Serial comparison-only OpenSpiel scalar audit of published own policies."""

import json
import math
import os
import resource
import signal
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from known_turn_clipped_transfer.native import save
from known_turn_late_window.plan import context
from river_generalization.native import installed_reference

from known_turn_zero_mass_anchor.gate import (
    OWN,
    clean_head,
    require_audit_admission,
    source_fingerprint,
)
from known_turn_zero_mass_anchor.plan import contract
from poker_ai.postflop.controlled_checkpoints import pack_policy, read_snapshot
from poker_ai.postflop.learning_training import score_data
from poker_ai.postflop.range_reply import compare as own_compare
from poker_ai.solver_validation.matched_array_reference import ScalarReference, compare

INTERNAL_SECONDS = 780
MAX_RSS = 1_500_000_000


def rss_bytes() -> int:
    """Current worker peak RSS in bytes on supported platforms."""
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return int(peak * (1 if sys.platform == "darwin" else 1024))


def check_memory() -> int:
    peak = rss_bytes()
    if peak >= MAX_RSS:
        raise MemoryError(f"strict native worker RSS cap reached: {peak} bytes")
    return peak


def worker(root: Path, index: int, output: Path) -> None:
    """Independently compare both saved own arms in one fixed game."""
    data = contract(root)
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    require_audit_admission(root, fingerprint)
    if index not in range(4):
        raise ValueError("outside fixed audit game grid")
    item = data["inputs"][index]
    started = time.perf_counter()
    output.mkdir(parents=True, exist_ok=False)
    save(
        output / "started.json",
        dict(index=index, game=item["game"], head=head, source_fingerprint=fingerprint),
    )
    rows: list[dict[str, Any]] = []
    try:
        runtime = installed_reference()
        if runtime["license_sha256"] != data["reference"]["installed_license_sha256"]:
            raise ArithmeticError("pinned OpenSpiel license changed")
        scoring = context(root, item["game"])
        check_memory()
        refs = ScalarReference(scoring.exact), ScalarReference(scoring.partition)
        own: dict[str, Any] = json.loads(
            (root / OWN / f"game{index:02d}.json").read_bytes()
        )
        if (
            own["status"] != "completed"
            or own["game"] != item["game"]
            or own["source_fingerprint"] != fingerprint
        ):
            raise ArithmeticError("published own identity changed")
        saved_parent: dict[str, Any] = json.loads(
            (
                root
                / "results/known-turn-streaming-preflight/own"
                / f"game{index:02d}.json"
            ).read_bytes()
        )
        arms = (
            (
                "unanchored",
                root / item["unanchored_policy_file"],
                saved_parent["policy_receipt"],
                saved_parent["policy_metadata"],
                own["unanchored_score"],
            ),
            (
                "candidate",
                root / OWN / f"path{index:02d}" / own["candidate_file"],
                own["candidate_receipt"],
                own["candidate_metadata"],
                own["candidate_score"],
            ),
        )
        for name, path, receipt, metadata, expected in arms:
            policy = read_snapshot(path, scoring.partition, receipt, metadata)
            check_memory()
            score = scoring.score(policy)
            check_memory()
            if own_compare(score_data(scoring, score), expected) > 1e-9:
                raise ArithmeticError("published own score changed before native audit")
            detail = dict(
                policy=pack_policy(scoring.partition, policy),
                metrics=score.metrics,
                responses=score.responses,
                replies=[
                    {
                        key: pack_policy(scoring.exact, reply)
                        for key, reply in group.items()
                    }
                    for group in score.replies
                ],
            )
            native = compare(scoring, refs, detail)
            peak = check_memory()
            error = native["maximum_error_chips"]
            if not math.isfinite(error) or error >= 1e-9:
                raise ArithmeticError("strict independent scalar audit failed")
            row = dict(
                index=index,
                game=item["game"],
                arm=name,
                policy_sha256=receipt["policy_sha256"],
                native=native,
                peak_rss_bytes=peak,
            )
            save(output / f"{name}.json", row)
            rows.append(row)
        save(
            output / "result.json",
            dict(
                status="completed",
                index=index,
                game=item["game"],
                head=head,
                source_fingerprint=fingerprint,
                runtime=runtime,
                rows=rows,
                peak_rss_bytes=check_memory(),
                elapsed_seconds=time.perf_counter() - started,
                comparison_only=True,
            ),
        )
    except BaseException as error:
        save(
            output / "failure.json",
            dict(
                status="failed_retained",
                index=index,
                game=item["game"],
                head=head,
                source_fingerprint=fingerprint,
                completed_arms=len(rows),
                error=dict(type=type(error).__name__, reason=str(error)),
                peak_rss_bytes=rss_bytes(),
                elapsed_seconds=time.perf_counter() - started,
            ),
        )
        raise


def worker_command(root: Path, index: int, output: Path) -> list[str]:
    """Call only the registered serial worker with a unique output."""
    if index not in range(4) or not output.is_relative_to(root):
        raise ValueError("unregistered native worker command")
    return [
        sys.executable,
        "scripts/study_known_turn_zero_mass_anchor.py",
        "native-child",
        "--index",
        str(index),
        "--output",
        str(output),
    ]


def audit(root: Path, output: Path) -> None:
    """Own, time and retain all four independent worker results."""
    data = contract(root)
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    require_audit_admission(root, fingerprint)
    started = time.perf_counter()
    output.mkdir(parents=True, exist_ok=False)
    save(
        output / "started.json",
        dict(status="started", head=head, source_fingerprint=fingerprint, cases=4),
    )
    rows: list[dict[str, Any]] = []
    active: subprocess.Popen[bytes] | None = None
    try:
        for index, item in enumerate(data["inputs"]):
            if time.perf_counter() - started >= INTERNAL_SECONDS:
                raise TimeoutError("native internal 780-second stop")
            child_output = output / f"path{index:02d}"
            command = worker_command(root, index, child_output)
            with (output / f"path{index:02d}.log").open("x") as stream:
                active = subprocess.Popen(
                    command,
                    cwd=root,
                    stdout=stream,
                    stderr=subprocess.STDOUT,
                    start_new_session=True,
                )
                save(
                    output / f"path{index:02d}-started.json",
                    dict(
                        index=index,
                        game=item["game"],
                        child_pid=active.pid,
                        command=command,
                    ),
                )
                remaining = INTERNAL_SECONDS - (time.perf_counter() - started)
                if remaining <= 0:
                    raise TimeoutError("native internal 780-second stop")
                try:
                    code = active.wait(timeout=remaining)
                except subprocess.TimeoutExpired as error:
                    raise TimeoutError(
                        "native worker exceeded internal stop"
                    ) from error
            active = None
            if code != 0:
                raise RuntimeError(f"fixed native worker {index} exited {code}")
            result: dict[str, Any] = json.loads(
                (child_output / "result.json").read_bytes()
            )
            if (
                result["status"] != "completed"
                or result["index"] != index
                or result["game"] != item["game"]
                or result["source_fingerprint"] != fingerprint
                or [row["arm"] for row in result["rows"]] != ["unanchored", "candidate"]
                or not 0 < result["peak_rss_bytes"] < MAX_RSS
            ):
                raise ArithmeticError("fixed native worker result invalid")
            save(output / f"game{index:02d}.json", result)
            rows.extend(result["rows"])
        elapsed = time.perf_counter() - started
        if elapsed >= INTERNAL_SECONDS or len(rows) != 8:
            raise TimeoutError("native audit grid incomplete within internal stop")
        save(
            output / "result.json",
            dict(
                status="completed",
                head=head,
                source_fingerprint=fingerprint,
                rows=rows,
                seconds=elapsed,
                maximum_error_chips=max(
                    row["native"]["maximum_error_chips"] for row in rows
                ),
                maximum_child_peak_rss_bytes=max(
                    json.loads((output / f"game{i:02d}.json").read_bytes())[
                        "peak_rss_bytes"
                    ]
                    for i in range(4)
                ),
                comparison_only=True,
                reference=data["reference"],
            ),
        )
    except BaseException as error:
        if active is not None and active.poll() is None:
            os.killpg(active.pid, signal.SIGTERM)
            try:
                active.wait(timeout=10)
            except subprocess.TimeoutExpired:
                os.killpg(active.pid, signal.SIGKILL)
                active.wait()
        save(
            output / "failure.json",
            dict(
                status="failed_retained",
                head=head,
                source_fingerprint=fingerprint,
                completed_arms=len(rows),
                error=dict(type=type(error).__name__, reason=str(error)),
                whole_seconds=time.perf_counter() - started,
            ),
        )
        raise
