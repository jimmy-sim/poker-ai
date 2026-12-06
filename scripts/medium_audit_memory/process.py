"""Sequential, bounded child orchestration with retained partial results."""

from __future__ import annotations

import json
import resource
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from medium_fixed_opponent_transfer.returns import save

from medium_audit_memory.gate import (
    PROFILE,
    PROOF,
    SOURCE,
    clean_head,
    contract,
    require_admission,
    require_stage,
    source_fingerprint,
)
from medium_audit_memory.math import forecast, reconcile


def parent_peak_rss() -> int:
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return peak if sys.platform == "darwin" else peak * 1024


def live_rss(pid: int) -> int:
    """Read one active process's resident KiB via the OS; absent means exited."""
    reading = subprocess.run(
        ["ps", "-o", "rss=", "-p", str(pid)],
        capture_output=True,
        text=True,
        check=False,
    )
    return (
        int(reading.stdout.strip()) * 1024
        if reading.returncode == 0 and reading.stdout.strip()
        else 0
    )


def stop_owned_child(child: subprocess.Popen[bytes]) -> None:
    """Reap a child even when a receipt or monitor step itself fails."""
    if child.poll() is None:
        child.terminate()
        try:
            child.wait(timeout=10)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait(timeout=10)


def run_children(root: Path, output: Path, *, score_blind: bool) -> None:
    """Start one ordered cold child at a time, with one whole-stage deadline."""
    settings = contract(root)
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    require_stage(root, SOURCE, "source_qualified", fingerprint)
    if not score_blind:
        require_admission(root, fingerprint)
    output.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    cap = (
        settings["score_blind_profile_cap_seconds"]
        if score_blind
        else settings["audit_whole_cap_seconds"]
    )
    reserve = 0 if score_blind else settings["audit_failure_save_reserve_seconds"]
    rows: list[dict[str, Any]] = []
    active: dict[str, Any] | None = None
    child: subprocess.Popen[bytes] | None = None
    parent_cpu_started = time.process_time()
    try:
        for index, (game, arm) in enumerate(
            (g, a) for g in settings["games"] for a in settings["arms"]
        ):
            elapsed = time.perf_counter() - started
            if elapsed >= cap - reserve:
                raise TimeoutError("whole-stage work deadline reached")
            case = output / f"case{index:02d}.json"
            log = output / f"case{index:02d}.log"
            events = case.with_suffix(".events.jsonl")
            command = [
                sys.executable,
                str(root / "scripts/run_medium_audit_memory.py"),
                "child",
                str(index // 2),
                str(index % 2),
                str(case),
                "--score-blind" if score_blind else "--audit",
            ]
            with log.open("x") as stream:
                child = subprocess.Popen(
                    command, cwd=root, stdout=stream, stderr=subprocess.STDOUT
                )
                active = dict(
                    pid=child.pid,
                    command=command,
                    game=game,
                    arm=arm,
                    log=log.as_posix(),
                    events=events.as_posix(),
                )
                save(
                    output / f"case{index:02d}-started.json",
                    dict(active, head=head, started_unix=time.time()),
                )
                highest_live = 0
                while child.poll() is None:
                    observed_rss = live_rss(child.pid)
                    if observed_rss == 0 and child.poll() is None:
                        raise RuntimeError("live child RSS sample unavailable")
                    highest_live = max(highest_live, observed_rss)
                    if (
                        highest_live >= settings["rss_cap_bytes_strict"]
                        or parent_peak_rss() >= settings["rss_cap_bytes_strict"]
                    ):
                        stop_owned_child(child)
                        raise MemoryError("strict resident-memory cap reached")
                    if time.perf_counter() - started >= cap - reserve:
                        stop_owned_child(child)
                        raise TimeoutError("whole-stage work deadline reached")
                    time.sleep(1)
                if child.returncode:
                    raise RuntimeError(
                        f"case{index:02d} child exit {child.returncode}; see {log}"
                    )
            row: dict[str, Any] = json.loads(case.read_bytes())
            if (
                row["game"] != game
                or row["arm"] != arm
                or row["score_blind"] != score_blind
                or row["source_fingerprint"] != fingerprint
            ):
                raise ArithmeticError("child case identity changed")
            if (
                max(row["peak_rss_bytes"], highest_live)
                >= settings["rss_cap_bytes_strict"]
            ):
                raise MemoryError("strict child resident-memory cap reached")
            row["highest_sampled_rss_bytes"] = highest_live
            rows.append(row)
            active = None
            child = None
        if parent_peak_rss() >= settings["rss_cap_bytes_strict"]:
            raise MemoryError("strict parent resident-memory cap reached")
        result: dict[str, Any] = dict(
            status="profile_complete" if score_blind else "audit_complete",
            head=head,
            source_fingerprint=fingerprint,
            rows=rows,
            seconds=time.perf_counter() - started,
            parent_cpu_seconds=time.process_time() - parent_cpu_started,
            parent_peak_rss_bytes=parent_peak_rss(),
        )
        if score_blind:
            if result["seconds"] >= cap:
                raise TimeoutError("score-blind profile cap reached")
        else:
            result["reconciliation"] = reconcile(rows, settings)
            if result["seconds"] >= cap - reserve:
                raise TimeoutError("audit work deadline reached")
        save(output / "result.json", result)
    except BaseException as error:
        if child is not None:
            stop_owned_child(child)
        save(
            output / "failure.json",
            dict(
                status="failed_retained",
                head=head,
                source_fingerprint=fingerprint,
                rows=rows,
                active=active,
                seconds=time.perf_counter() - started,
                parent_cpu_seconds=time.process_time() - parent_cpu_started,
                parent_peak_rss_bytes=parent_peak_rss(),
                error=dict(type=type(error).__name__, reason=str(error)),
            ),
        )
        raise


def admit(root: Path, output: Path) -> None:
    """Publish one immutable admission decision from the eight-child profile."""
    settings = contract(root)
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    require_stage(root, SOURCE, "source_qualified", fingerprint)
    require_stage(root, PROOF, "proof_passed", fingerprint)
    require_stage(root, PROFILE, "profile_published", fingerprint)
    profile: dict[str, Any] = json.loads((root / PROFILE / "result.json").read_bytes())
    cases = [(g, a) for g in settings["games"] for a in settings["arms"]]
    if (
        profile["status"] != "profile_complete"
        or [(row["game"], row["arm"]) for row in profile["rows"]] != cases
        or any(
            not row["score_blind"]
            or row["peak_rss_bytes"] >= settings["rss_cap_bytes_strict"]
            or row["highest_sampled_rss_bytes"] >= settings["rss_cap_bytes_strict"]
            for row in profile["rows"]
        )
        or profile["seconds"] >= settings["score_blind_profile_cap_seconds"]
        or profile["parent_peak_rss_bytes"] >= settings["rss_cap_bytes_strict"]
    ):
        raise ArithmeticError("complete capped score-blind profile missing")
    decision = forecast([float(row["seconds"]) for row in profile["rows"]], settings)
    save(
        output / "decision.json",
        dict(decision, head=head, source_fingerprint=fingerprint),
    )
    if decision["status"] != "admitted":
        raise ArithmeticError("strict prospective forecast rejected")
