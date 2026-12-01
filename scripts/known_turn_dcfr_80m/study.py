"""One fixed fictional proof, 24-path profile and eight-path own comparison."""

import json
import os
import resource
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
from known_turn_standard_dcfr.capture import capture_path as dcfr_capture
from known_turn_standard_dcfr.capture import replay_path as dcfr_replay
from known_turn_standard_dcfr.plan import context
from turn_exact_transfer.capture import capture_path as control_capture
from turn_exact_transfer.capture import replay_path as control_replay
from turn_exact_transfer.learning import PathSpec

from known_turn_dcfr_80m.forecast import own_forecast
from known_turn_dcfr_80m.gate import (
    PROFILE,
    clean_head,
    require_admission,
    require_profile,
    require_proof,
    require_source,
    source_fingerprint,
)
from known_turn_dcfr_80m.plan import (
    ACTUAL_WORK,
    CANDIDATE,
    CONTROL,
    GAMES,
    LABELS,
    MAX_RSS,
    PROFILE_WORK,
    contract,
    paths,
)
from poker_ai.evaluation.opponent_learning_contexts import software_context
from poker_ai.postflop.cell_process import Send, run_batch
from poker_ai.postflop.controlled_checkpoints import read_snapshot
from poker_ai.postflop.river_study import Deadline
from poker_ai.reproducibility import runtime_environment


def save(path: Path, record: dict[str, Any]) -> None:
    """Create and sync one result or failure without overwriting it."""
    with path.open("x") as stream:
        json.dump(record, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())


def rss_bytes() -> int:
    """Read high-water process RSS in bytes on macOS and Linux."""
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (
        1 if sys.platform == "darwin" else 1024
    )


def capture(
    scoring: Any,
    spec: PathSpec,
    folder: Path,
    binding: str,
    labels: tuple[int, ...],
    deadline: Deadline,
) -> dict[str, Any]:
    """Use only the two historical, unchanged learning and snapshot paths."""
    if spec.arm == CONTROL:
        return control_capture(scoring, spec, folder, binding, labels, deadline)
    if spec.arm == CANDIDATE:
        return dcfr_capture(scoring, spec, folder, binding, labels, deadline)
    raise ArithmeticError("fixed arm changed")


def replay(scoring: Any, spec: PathSpec, folder: Path) -> dict[str, Any]:
    """Recompute all saved own scores and reach support independently."""
    if spec.arm == CONTROL:
        return control_replay(scoring, folder)
    if spec.arm == CANDIDATE:
        return dcfr_replay(scoring, folder)
    raise ArithmeticError("fixed arm changed")


def verify_work(saved: dict[str, Any], spec: PathSpec, labels: tuple[int, ...]) -> None:
    """Reject missing readouts or a non-first complete charged crossing."""
    expected = dict(zip(LABELS, ACTUAL_WORK, strict=True))
    if (
        saved["path"] != dict(index=spec.index, game=spec.game, arm=spec.arm, seed=0)
        or saved["labels"] != list(labels)
        or len(saved["captures"]) != 2 * len(labels)
        or saved["final_work"]
        != (5_058_978 if labels == (PROFILE_WORK,) else ACTUAL_WORK[-1])
    ):
        raise ArithmeticError("80m path identity, readouts or final work changed")
    for row in saved["captures"]:
        label = row["metadata"]["work_label"]
        actual = 5_058_978 if labels == (PROFILE_WORK,) else expected[label]
        if row["metadata"]["total_work"] != actual:
            raise ArithmeticError("40m/80m first complete work crossing changed")


def verify_published_40m(
    root: Path, scoring: Any, spec: PathSpec, folder: Path, saved: dict[str, Any]
) -> dict[str, float]:
    """Reproduce the prior 40m average before accepting an 80m trajectory."""
    old_index = (
        (2 * GAMES.index(spec.game) + 1)
        if spec.arm == CONTROL
        else GAMES.index(spec.game)
    )
    old_root = (
        "results/known-turn-collision-medium-transfer/own"
        if spec.arm == CONTROL
        else "results/known-turn-standard-dcfr/own"
    )
    old_folder = root / old_root / "study" / f"path{old_index:02d}"
    old_summary: dict[str, Any] = json.loads((old_folder / "summary.json").read_bytes())
    if (
        old_summary["path"]["game"] != spec.game
        or old_summary["path"]["arm"] != spec.arm
    ):
        raise ArithmeticError("published 40m replay arm/game changed")
    old_name = "linear_average" if spec.arm == CONTROL else "average"
    old_rows = [
        r
        for r in old_summary["captures"]
        if r["metadata"]["work_label"] == LABELS[0]
        and r["metadata"]["readout"] == old_name
    ]
    new_rows = [
        r
        for r in saved["captures"]
        if r["metadata"]["work_label"] == LABELS[0]
        and r["metadata"]["readout"] == old_name
    ]
    if len(old_rows) != 1 or len(new_rows) != 1:
        raise ArithmeticError("published or new 40m average missing")
    old, new = old_rows[0], new_rows[0]
    tree = scoring.partition
    old_policy = read_snapshot(
        old_folder / old["file"], tree, old["receipt"], old["metadata"]
    )
    new_policy = read_snapshot(
        folder / new["file"], tree, new["receipt"], new["metadata"]
    )
    probability_error = float(np.max(np.abs(old_policy - new_policy)))
    metric = "exact_exploitability_chips"
    scalar_error = abs(
        old["score"]["metrics"][metric] - new["score"]["metrics"][metric]
    )
    if probability_error > 1e-9 or scalar_error > 1e-9:
        raise ArithmeticError("fresh 40m trajectory failed published replay")
    return {
        "maximum_probability_error": probability_error,
        "scalar_error_chips": scalar_error,
    }


def worker(
    slot: int, indices: list[int], payload: dict[str, Any], send: Send
) -> dict[str, Any]:
    """Run one fixed wet or dry worker, retaining each complete path first."""
    root = Path(payload["root"])
    output = Path(payload["output"])
    deadline: Deadline = payload["deadline"]
    profile = payload["stage"] == "profile"
    specs = paths()
    summaries: list[dict[str, Any]] = []
    for index in indices:
        deadline.check()
        started = time.perf_counter()
        spec = specs[index % len(specs)]
        repeat = index // len(specs)
        labels = (PROFILE_WORK,) if profile else LABELS
        folder = (
            output
            / (f"repeat{repeat}" if profile else "study")
            / f"path{spec.index:02d}"
        )
        send(dict(kind="cell", phase="started", index=index, repeat=repeat, slot=slot))
        scoring = context(root, spec.game)
        saved = capture(scoring, spec, folder, payload["fingerprint"], labels, deadline)
        verify_work(saved, spec, labels)
        replay(scoring, spec, folder)
        replay_40m = (
            None
            if profile
            else verify_published_40m(root, scoring, spec, folder, saved)
        )
        rss = rss_bytes()
        summary = dict(
            index=index,
            repeat=repeat,
            path=saved["path"],
            final_work=saved["final_work"],
            captures=len(saved["captures"]),
            whole_path_seconds=time.perf_counter() - started,
            worker_peak_rss_bytes=rss,
            replay_40m=replay_40m,
        )
        summaries.append(summary)
        if rss >= MAX_RSS:
            raise MemoryError("strict 80m worker RSS cap reached")
        send(
            dict(kind="cell", phase="completed", index=index, repeat=repeat, slot=slot)
        )
    return dict(slot=slot, summaries=summaries)


def complete_rows(record: dict[str, Any], count: int) -> list[dict[str, Any]]:
    """Require each fixed indexed worker summary exactly once."""
    if record.get("status") != "completed" or record.get("worker_count") != 2:
        raise ArithmeticError("incomplete 80m worker grid")
    rows = [
        row
        for worker_row in record["workers"]
        for message in worker_row["messages"]
        if message["kind"] == "done"
        for row in message["summary"]["summaries"]
    ]
    if len(rows) != count or {row["index"] for row in rows} != set(range(count)):
        raise ArithmeticError("fixed profile or study path missing")
    return rows


def run_stage(stage: str, root: Path, output: Path) -> None:
    """Apply source, proof and admission gates before one real stage."""
    contract(root)
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    require_source(root, fingerprint)
    if stage in ("profile", "study"):
        require_proof(root, fingerprint)
    if stage == "study":
        require_admission(root, fingerprint)
    deadline = Deadline({"proof": 60, "profile": 780, "study": 7080}[stage])
    output.mkdir(parents=True, exist_ok=False)
    save(
        output / "started.json",
        dict(
            stage=stage,
            head=head,
            source_fingerprint=fingerprint,
            runtime=runtime_environment(),
        ),
    )
    record: dict[str, Any] = {}
    try:
        if stage == "proof":
            scoring = software_context(0).scoring["coarse"]
            for index, arm in enumerate((CONTROL, CANDIDATE)):
                spec = PathSpec(index, "FICTIONAL_SIGNAL_GAME", arm)
                folder = output / "toy" / f"path{index:02d}"
                saved = capture(
                    scoring, spec, folder, fingerprint, (80, 240, 720), deadline
                )
                replay(scoring, spec, folder)
                if len(saved["captures"]) != 6 or saved["final_work"] < 720:
                    raise ArithmeticError("fictional paired proof incomplete")
            record = dict(
                status="completed",
                fictional_only=True,
                real_policy_opened=False,
                paths=2,
            )
        else:
            count = 24 if stage == "profile" else 8
            payload = dict(
                root=str(root),
                output=str(output),
                stage=stage,
                deadline=deadline,
                fingerprint=fingerprint,
            )
            run_batch(count, 2, worker, payload, deadline, record)
            rows = complete_rows(record, count)
            if any(
                row["captures"] != (2 if stage == "profile" else 4)
                or row["worker_peak_rss_bytes"] >= MAX_RSS
                for row in rows
            ):
                raise ArithmeticError("fixed readouts or memory cap failed")
            if stage == "profile":
                save(output / "forecast.json", own_forecast(record))
            elif any(row["replay_40m"] is None for row in rows):
                raise ArithmeticError("published 40m replay missing")
        deadline.check()
        record.update(stage=stage, head=head, source_fingerprint=fingerprint)
        save(output / "result.json", record)
    except BaseException as error:
        record.update(
            status="failed_retained",
            stage=stage,
            failure=dict(type=type(error).__name__, reason=str(error)),
        )
        save(output / "failure.json", record)
        raise


def admit(root: Path, output: Path) -> None:
    """Recompute the fixed own forecast from already published profile bytes."""
    contract(root)
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    require_profile(root, fingerprint)
    profile: dict[str, Any] = json.loads((root / PROFILE / "result.json").read_bytes())
    decision = own_forecast(profile)
    output.mkdir(parents=True, exist_ok=False)
    save(output / "decision.json", decision)
    save(
        output / "receipt.json",
        dict(head=head, source_fingerprint=fingerprint, status=decision["status"]),
    )
    if decision["status"] != "admitted":
        raise ArithmeticError("fixed 80m own forecast rejected")
