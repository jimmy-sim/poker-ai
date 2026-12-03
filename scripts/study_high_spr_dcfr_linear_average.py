"""Run the frozen gamma-one proof, profile, admission and two known paths."""

import argparse
import json
import os
import resource
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
from high_spr_dcfr_linear_average.capture import capture_path, replay_path
from high_spr_dcfr_linear_average.forecast import own_forecast
from high_spr_dcfr_linear_average.gate import (
    PROFILE,
    clean_head,
    require_admission,
    require_archive,
    require_proof,
    require_source,
    source_fingerprint,
)
from high_spr_dcfr_linear_average.plan import (
    ARM,
    CONTROL_POLICIES,
    CONTROL_WORK,
    GAMES,
    LABELS,
    MAX_RSS,
    context,
    require_control_archive,
)
from high_spr_dcfr_linear_average.proof import fictional_math
from turn_exact_transfer.learning import PathSpec

from poker_ai.evaluation.opponent_learning_contexts import software_context
from poker_ai.postflop.controlled_checkpoints import read_snapshot
from poker_ai.postflop.river_study import Deadline
from poker_ai.reproducibility import runtime_environment


def save(path: Path, value: dict[str, Any]) -> None:
    """Write one new durable record; never replace earlier evidence."""
    temporary = path.with_suffix(path.suffix + ".tmp")
    if path.exists() or temporary.exists():
        raise FileExistsError("retain prior gamma-one stage record")
    with temporary.open("w") as stream:
        stream.write(
            json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n"
        )
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(path)


def rss_bytes() -> int:
    """Current process high-water RSS in bytes on macOS or Linux."""
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (
        1 if sys.platform == "darwin" else 1024
    )


def _capture(
    root: Path,
    game: str,
    index: int,
    folder: Path,
    fingerprint: str,
    labels: tuple[int, ...],
    deadline: Deadline,
) -> dict[str, Any]:
    """Train and independently replay one frozen candidate path."""
    scoring = context(root, game)
    saved = capture_path(
        scoring, PathSpec(index, game, ARM), folder, fingerprint, labels, deadline
    )
    replay_path(scoring, folder)
    if rss_bytes() >= MAX_RSS:
        raise MemoryError("strict gamma-one worker RSS cap reached")
    return saved


def _control_snapshot(
    root: Path, game: str, work: int, readout: str
) -> tuple[Any, Any]:
    """Decode an authenticated original gamma-two policy, never retrain it."""
    path_index = 1 if game == GAMES[0] else 7
    folder = (
        root
        / "results/dcfr-high-spr-80m-new-physical/own/study"
        / f"path{path_index:02d}"
    )
    summary = json.loads((folder / "summary.json").read_bytes())
    rows = [
        row
        for row in summary["captures"]
        if row["metadata"]["work_label"] == work
        and row["metadata"]["readout"] == readout
    ]
    if len(rows) != 1:
        raise ArithmeticError("pinned control capture absent or repeated")
    row = rows[0]
    if (
        row["metadata"]["total_work"] != CONTROL_WORK[(game, work)]
        or row["receipt"]["policy_sha256"] != CONTROL_POLICIES[(game, work, readout)]
    ):
        raise ArithmeticError("pinned control policy identity changed")
    scoring = context(root, game)
    policy = read_snapshot(
        folder / row["file"], scoring.partition, row["receipt"], row["metadata"]
    )
    return scoring, policy


def _current_parity(root: Path, output: Path) -> list[dict[str, Any]]:
    """Treat any current-policy discrepancy as a correctness failure."""
    require_control_archive(root)
    results: list[dict[str, Any]] = []
    for index, game in enumerate(GAMES):
        for work in LABELS:
            scoring, control = _control_snapshot(root, game, work, "current")
            folder = output / "study" / f"path{index:02d}"
            summary = json.loads((folder / "summary.json").read_bytes())
            rows = [
                row
                for row in summary["captures"]
                if row["metadata"]["work_label"] == work
                and row["metadata"]["readout"] == "current"
            ]
            if len(rows) != 1:
                raise ArithmeticError("candidate current capture absent or repeated")
            row = rows[0]
            if row["metadata"]["total_work"] != CONTROL_WORK[(game, work)]:
                raise ArithmeticError("candidate/control charged work differs")
            candidate = read_snapshot(
                folder / row["file"],
                scoring.partition,
                row["receipt"],
                row["metadata"],
            )
            error = float(np.max(np.abs(candidate - control)))
            control_score = scoring.score(control).metrics["exact_exploitability_chips"]
            candidate_score = scoring.score(candidate).metrics[
                "exact_exploitability_chips"
            ]
            scalar_error = abs(candidate_score - control_score)
            results.append(
                dict(
                    game=game,
                    work_label=work,
                    current_policy_max_abs_error=error,
                    current_scalar_abs_error_chips=scalar_error,
                )
            )
            if error > 1e-12 or scalar_error >= 1e-9:
                raise ArithmeticError("gamma-one current-policy parity failed")
    return results


def run(stage: str, root: Path, output: Path) -> None:
    """Execute one permitted stage with immutable partial and failure records."""
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    require_source(root, fingerprint)
    if stage in ("profile", "own"):
        require_proof(root, fingerprint)
    if stage == "own":
        require_admission(root, fingerprint)
    if stage != "proof":
        require_control_archive(root)
    deadline = Deadline({"proof": 60, "profile": 480, "own": 1680}[stage])
    output.mkdir(parents=True, exist_ok=False)
    save(
        output / "started.json",
        dict(
            stage=stage,
            status="running",
            head=head,
            source_fingerprint=fingerprint,
            runtime=runtime_environment(),
            pid=os.getpid(),
        ),
    )
    started = time.perf_counter()
    record: dict[str, Any] = {}
    try:
        if stage == "proof":
            math_record = fictional_math()
            scoring = software_context(0).scoring["coarse"]
            fixture = PathSpec(0, "FICTIONAL_SIGNAL_GAME", ARM)
            folder = output / "fictional" / "path00"
            saved = capture_path(
                scoring, fixture, folder, fingerprint, (80, 240, 720), deadline
            )
            replay_path(scoring, folder)
            if len(saved["captures"]) != 6:
                raise ArithmeticError("fictional readout grid incomplete")
            record = dict(**math_record, captures=6, real_policy_opened=False)
        else:
            rows: list[dict[str, Any]] = []
            for repeat in range(3 if stage == "profile" else 1):
                for index, game in enumerate(GAMES):
                    deadline.check()
                    path_started = time.perf_counter()
                    folder = (
                        output
                        / (f"repeat{repeat}" if stage == "profile" else "study")
                        / f"path{index:02d}"
                    )
                    labels = (5_000_000,) if stage == "profile" else LABELS
                    saved = _capture(
                        root, game, index, folder, fingerprint, labels, deadline
                    )
                    row = dict(
                        game=game,
                        index=index,
                        repeat=repeat,
                        actual_profile_work=saved["final_work"],
                        whole_path_seconds=time.perf_counter() - path_started,
                        peak_rss_bytes=rss_bytes(),
                        captures=len(saved["captures"]),
                    )
                    rows.append(row)
                    save(output / f"path-{repeat}-{index}.json", row)
            record = dict(paths=rows)
            if stage == "own":
                record["current_parity"] = _current_parity(root, output)
        deadline.check()
        if rss_bytes() >= MAX_RSS:
            raise MemoryError("strict gamma-one stage RSS cap reached")
        record.update(
            status="completed",
            stage=stage,
            head=head,
            source_fingerprint=fingerprint,
            whole_seconds=time.perf_counter() - started,
            peak_rss_bytes=rss_bytes(),
        )
        save(output / "result.json", record)
    except BaseException as error:
        save(
            output / "failure.json",
            dict(
                status="failed_retained",
                stage=stage,
                head=head,
                source_fingerprint=fingerprint,
                whole_seconds=time.perf_counter() - started,
                peak_rss_bytes=rss_bytes(),
                failure=dict(type=type(error).__name__, reason=str(error)),
            ),
        )
        raise


def admit(root: Path, output: Path) -> None:
    """Recompute the published six-profile forecast without retraining."""
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    require_proof(root, fingerprint)
    require_archive(root, root / PROFILE, "profile_published", fingerprint)
    record = json.loads((root / PROFILE / "result.json").read_bytes())
    decision = own_forecast(record)
    output.mkdir(parents=True, exist_ok=False)
    save(output / "decision.json", decision)
    save(
        output / "receipt.json",
        dict(head=head, source_fingerprint=fingerprint, status=decision["status"]),
    )
    if decision["status"] != "admitted":
        raise ArithmeticError("conservative gamma-one own forecast rejected")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("proof", "profile", "admit", "own"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    if args.output.exists() or args.output.is_symlink():
        raise FileExistsError("retain previous gamma-one stage output")
    os.environ.pop("PYTHONPATH", None)
    if args.stage == "admit":
        admit(root, args.output.resolve())
    else:
        run(args.stage, root, args.output.resolve())


if __name__ == "__main__":
    main()
