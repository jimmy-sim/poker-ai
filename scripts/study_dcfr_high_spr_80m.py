"""Run fixed paired proof, 5m profiles, admission or 80m high-SPR grid."""

import argparse
import json
import os
import resource
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
from dcfr_high_spr_80m.forecast import own_forecast
from dcfr_high_spr_80m.gate import (
    PROFILE,
    PROOF,
    clean_head,
    require_admission,
    require_archive,
    require_source,
    source_fingerprint,
)
from dcfr_high_spr_80m.plan import (
    CANDIDATE,
    CONTROL,
    LABELS,
    MAX_RSS,
    PROFILE_WORK,
    context,
    contract,
    paths,
)
from dcfr_high_spr_accounting.capture import (
    capture_path as capture_candidate,
)
from dcfr_high_spr_accounting.capture import (
    replay_path as replay_candidate,
)
from known_turn_standard_dcfr.proof import fictional_math
from turn_exact_transfer.capture import (
    capture_path as capture_control,
)
from turn_exact_transfer.capture import (
    replay_path as replay_control,
)
from turn_exact_transfer.learning import PathSpec

from poker_ai.evaluation.opponent_learning_contexts import software_context
from poker_ai.postflop.cell_process import Send, run_batch
from poker_ai.postflop.controlled_checkpoints import read_snapshot
from poker_ai.postflop.river_study import Deadline
from poker_ai.reproducibility import runtime_environment


def save(path: Path, value: dict[str, Any]) -> None:
    """Write a durable new record without overwriting partial evidence."""
    temporary = path.with_suffix(path.suffix + ".tmp")
    if path.exists() or temporary.exists():
        raise FileExistsError("retain earlier high-SPR 80m record")
    with temporary.open("w") as stream:
        stream.write(json.dumps(value, sort_keys=True, indent=2) + "\n")
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(path)


def rss_bytes() -> int:
    """Return process high-water RSS in bytes on macOS and Linux."""
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (
        1 if sys.platform == "darwin" else 1024
    )


def replay(scoring: Any, spec: PathSpec, folder: Path) -> dict[str, Any]:
    """Replay the historical arm's saved scores without a reference policy."""
    if spec.arm == CANDIDATE:
        return replay_candidate(scoring, folder)
    if spec.arm == CONTROL:
        return replay_control(scoring, folder)
    raise ArithmeticError("fixed learner arm changed")


def verify_published_40m(
    root: Path, scoring: Any, spec: PathSpec, folder: Path, saved: dict[str, Any]
) -> dict[str, float]:
    """Require both fresh 40m readouts to reproduce PR #141 exactly enough."""
    old_folder = (
        root
        / "results/dcfr-high-spr-physical-transfer/own/study"
        / f"path{spec.index:02d}"
    )
    old: dict[str, Any] = json.loads((old_folder / "summary.json").read_bytes())
    if old["path"]["game"] != spec.game or old["path"]["arm"] != spec.arm:
        raise ArithmeticError("published PR141 replay path identity changed")
    errors: dict[str, float] = {}
    names = ("current", "linear_average" if spec.arm == CONTROL else "average")
    for name in names:
        previous = [
            row
            for row in old["captures"]
            if row["metadata"]["work_label"] == LABELS[0]
            and row["metadata"]["readout"] == name
        ]
        present = [
            row
            for row in saved["captures"]
            if row["metadata"]["work_label"] == LABELS[0]
            and row["metadata"]["readout"] == name
        ]
        if len(previous) != 1 or len(present) != 1:
            raise ArithmeticError("published/new PR141 40m readout missing")
        before, after = previous[0], present[0]
        if before["metadata"]["total_work"] != after["metadata"]["total_work"]:
            raise ArithmeticError("fresh 40m charged work changed")
        tree = scoring.partition
        old_policy = read_snapshot(
            old_folder / before["file"], tree, before["receipt"], before["metadata"]
        )
        new_policy = read_snapshot(
            folder / after["file"], tree, after["receipt"], after["metadata"]
        )
        probability_error = float(np.max(np.abs(old_policy - new_policy)))
        scalar_error = abs(
            before["score"]["metrics"]["exact_exploitability_chips"]
            - after["score"]["metrics"]["exact_exploitability_chips"]
        )
        if probability_error > 1e-9 or scalar_error > 1e-9:
            raise ArithmeticError("fresh 40m trajectory failed published PR141 replay")
        errors[name + "_maximum_probability_error"] = probability_error
        errors[name + "_scalar_error_chips"] = scalar_error
    return errors


def worker(
    slot: int, indices: list[int], payload: dict[str, Any], send: Send
) -> dict[str, Any]:
    """Keep wet and dry paths for each arm in the frozen worker partition."""
    root = Path(payload["root"])
    output = Path(payload["output"])
    deadline: Deadline = payload["deadline"]
    profile = payload["stage"] == "profile"
    summaries: list[dict[str, Any]] = []
    for index in indices:
        deadline.check()
        started = time.perf_counter()
        spec = paths()[index % len(paths())]
        repeat = index // len(paths())
        labels = (PROFILE_WORK,) if profile else LABELS
        folder = (
            output
            / (f"repeat{repeat}" if profile else "study")
            / f"path{spec.index:02d}"
        )
        send(dict(kind="cell", phase="started", index=index, repeat=repeat, slot=slot))
        scoring = context(root, spec.game)
        capture = capture_candidate if spec.arm == CANDIDATE else capture_control
        saved = capture(scoring, spec, folder, payload["fingerprint"], labels, deadline)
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
            raise ArithmeticError("fixed per-worker RSS cap exceeded")
        send(
            dict(kind="cell", phase="completed", index=index, repeat=repeat, slot=slot)
        )
    return dict(slot=slot, summaries=summaries)


def _done(record: dict[str, Any], count: int) -> list[dict[str, Any]]:
    """Require complete fixed worker grid and return each retained summary."""
    if record["status"] != "completed" or record["worker_count"] != 2:
        raise ArithmeticError("incomplete high-SPR 80m worker grid")
    rows = [
        item
        for worker_row in record["workers"]
        for message in worker_row["messages"]
        if message["kind"] == "done"
        for item in message["summary"]["summaries"]
    ]
    if len(rows) != count or {row["index"] for row in rows} != set(range(count)):
        raise ArithmeticError("fixed profile/own path summaries missing")
    return rows


def run_stage(stage: str, root: Path, output: Path) -> None:
    """Require each published prerequisite before crossing into real paths."""
    contract(root)
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    require_source(root, fingerprint)

    if stage in ("profile", "study"):
        require_archive(root, root / PROOF, "proof_passed", fingerprint)
    if stage == "study":
        require_admission(root, fingerprint)
    deadline = Deadline({"proof": 60, "profile": 780, "study": 7080}[stage])
    output.mkdir(parents=True, exist_ok=False)
    save(
        output / "started.json",
        dict(
            stage=stage,
            status="running",
            head=head,
            source_fingerprint=fingerprint,
            runtime=runtime_environment(),
        ),
    )
    record: dict[str, Any] = {}
    try:
        if stage == "proof":
            scoring = software_context(0).scoring["coarse"]
            math_record = fictional_math()
            summaries = []
            for index, spec in enumerate(paths()[:2]):
                fixture_spec = PathSpec(index, "FICTIONAL_SIGNAL_GAME", spec.arm)
                folder = output / "toy" / f"path{index:02d}"
                capture = (
                    capture_candidate if spec.arm == CANDIDATE else capture_control
                )
                replay = replay_candidate if spec.arm == CANDIDATE else replay_control
                saved = capture(
                    scoring, fixture_spec, folder, fingerprint, (80, 240, 720), deadline
                )
                replay(scoring, folder)
                summaries.append(saved)
            if summaries[0]["final_work"] != summaries[1]["final_work"] or any(
                len(row["captures"]) != 6 for row in summaries
            ):
                raise ArithmeticError("fictional paired work/readouts differ")
            record = {
                **math_record,
                "status": "completed",
                "fixture": "fictional signal game",
                "arms": (paths()[0].arm, paths()[1].arm),
                "captures_per_arm": 6,
                "final_work": summaries[0]["final_work"],
                "real_policy_opened": False,
            }
        else:
            count = len(paths()) * 3 if stage == "profile" else len(paths())
            payload = dict(
                root=str(root),
                output=str(output),
                stage=stage,
                deadline=deadline,
                fingerprint=fingerprint,
            )
            run_batch(count, 2, worker, payload, deadline, record)
            rows = _done(record, count)
            if any(
                row["captures"] != (2 if stage == "profile" else 4)
                or row["worker_peak_rss_bytes"] >= MAX_RSS
                or (stage == "study" and row["replay_40m"] is None)
                for row in rows
            ):
                raise ArithmeticError("fixed survey readouts or memory cap failed")
            if stage == "profile":
                save(output / "forecast.json", own_forecast(record))
            else:
                for first in range(0, len(paths()), 2):
                    control = json.loads(
                        (
                            output / "study" / f"path{first:02d}" / "summary.json"
                        ).read_bytes()
                    )
                    candidate = json.loads(
                        (
                            output / "study" / f"path{first + 1:02d}" / "summary.json"
                        ).read_bytes()
                    )
                    if control["path"]["game"] != candidate["path"]["game"]:
                        raise ArithmeticError("matched game identity changed")
                    for work in LABELS:
                        actual = [
                            {
                                row["metadata"]["total_work"]
                                for row in summary["captures"]
                                if row["metadata"]["work_label"] == work
                            }
                            for summary in (control, candidate)
                        ]
                        if len(actual[0]) != 1 or actual[0] != actual[1]:
                            raise ArithmeticError("paired charged work mismatch")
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
    """Recompute the strict forecast from complete published profile bytes."""
    contract(root)
    head = clean_head(root)
    fingerprint = source_fingerprint(root)

    require_source(root, fingerprint)
    for stage, status in (
        (PROOF, "proof_passed"),
        (PROFILE, "profile_published"),
    ):
        require_archive(root, root / stage, status, fingerprint)
    profile: dict[str, Any] = json.loads((root / PROFILE / "result.json").read_bytes())
    decision = own_forecast(profile)
    output.mkdir(parents=True, exist_ok=False)
    save(output / "decision.json", decision)
    save(
        output / "receipt.json",
        dict(
            head=head,
            source_fingerprint=fingerprint,
            profile=PROFILE.as_posix(),
            decision_status=decision["status"],
        ),
    )
    if decision["status"] != "admitted":
        raise ArithmeticError("strict high-SPR forecast rejected")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("proof", "profile", "admit", "study"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    if args.output.exists() or args.output.is_symlink():
        raise FileExistsError("retain earlier high-SPR output")
    os.environ.pop("PYTHONPATH", None)
    if args.stage == "admit":
        admit(root, args.output.resolve())
    else:
        run_stage(args.stage, root, args.output.resolve())


if __name__ == "__main__":
    main()
