"""Single-attempt, ordered issue-174 proof/profile/admission/return stages."""

from __future__ import annotations

import hashlib
import json
import math
import os
import platform
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from river_generalization.gate import require_archive

from high_spr_fixed_returns.core import STYLES, classify
from high_spr_fixed_returns.gate import require_source, source_fingerprint
from high_spr_fixed_returns.plan import contract
from high_spr_fixed_returns.worker import MAX_RSS, rss_bytes, save_new

BASE = Path("results/high-spr-fixed-returns")
STAGES = ("proof", "profile", "admission", "own", "audit")
STATUS = {
    "proof": "proof_passed",
    "profile": "profile_published",
    "admission": "admitted",
    "own": "own_published",
    "audit": "audit_passed",
}
CAPS = {"proof": 180, "profile": 120, "admission": 30, "own": 900, "audit": 900}


def clean_head(root: Path) -> str:
    """Require one immutable published source/evidence head before each stage."""
    if subprocess.check_output(["git", "status", "--porcelain=v1"], cwd=root):
        raise RuntimeError("stage requires a clean exact-source checkout")
    return subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=root, text=True
    ).strip()


def stage_prerequisites(root: Path, stage: str, fingerprint: str) -> None:
    """Enforce publication order; negative own evidence blocks audit."""
    require_source(root)
    if stage not in STAGES:
        raise ValueError("unknown registered stage")
    sequence = STAGES[: STAGES.index(stage)]
    for earlier in sequence:
        require_archive(root, root / BASE / earlier, STATUS[earlier], fingerprint)
    if stage == "audit":
        own: dict[str, Any] = json.loads((root / BASE / "own/result.json").read_bytes())
        if own["classification"] == "return_negative":
            raise ArithmeticError("frozen negative own gate prohibits audit")


def archive(output: Path, status: str, fingerprint: str) -> None:
    """Seal all stage records, including complete child logs and failures."""
    files = sorted(
        path
        for path in output.rglob("*")
        if path.is_file() and path.name != "manifest.json"
    )
    save_new(
        output / "manifest.json",
        {
            "status": status,
            "source_fingerprint": fingerprint,
            "files": [
                {
                    "file": path.relative_to(output).as_posix(),
                    "bytes": path.stat().st_size,
                    "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                }
                for path in files
            ],
        },
    )


def forecast(profile: dict[str, Any]) -> dict[str, Any]:
    """Apply the prospectively frozen conservative eight-child clock bound."""
    if profile["status"] != "completed" or len(profile["children"]) != 8:
        raise ArithmeticError("complete score-blind eight-child profile required")
    loads = [float(row["cold_load_seconds"]) for row in profile["children"]]
    if any(not math.isfinite(value) or value < 0 for value in loads):
        raise ArithmeticError("invalid cold-load clock")
    if any(row["peak_rss_bytes"] >= MAX_RSS for row in profile["children"]):
        raise MemoryError("profile child exceeded strict RSS cap")
    projected_load = 8 * max(loads)
    bound = 2 * (projected_load + 24 * 10) + 120
    return {
        "status": "admitted" if bound < 900 else "rejected",
        "max_child_cold_load_seconds": max(loads),
        "projected_load_seconds": projected_load,
        "conservative_bound_seconds": bound,
        "strict_cap_seconds": 900,
    }


def summarize_own(children: list[dict[str, Any]]) -> dict[str, Any]:
    """Retain all 24 roots and apply exactly the 12 frozen paired thresholds."""
    if len(children) != 8 or [row["path_index"] for row in children] != list(range(8)):
        raise ArithmeticError("fixed eight-policy root grid incomplete")
    paired: dict[str, dict[str, float]] = {}
    for i in range(0, 8, 2):
        signed, candidate = children[i], children[i + 1]
        if (
            signed["spot"] != candidate["spot"]
            or signed["arm"] != "signed"
            or candidate["arm"] != "dcfr"
            or set(signed["cells"]) != set(STYLES)
            or set(candidate["cells"]) != set(STYLES)
        ):
            raise ArithmeticError("saved root pair mismatched")
        paired[signed["spot"]] = {
            style: (
                candidate["cells"][style]["hero_return_chips"]
                - signed["cells"][style]["hero_return_chips"]
            )
            / 4
            for style in STYLES
        }
    verdict = classify(paired)
    game_means = {game: math.fsum(cells.values()) / 3 for game, cells in paired.items()}
    aggregate = (
        math.fsum(value for cells in paired.values() for value in cells.values()) / 12
    )
    return {
        "status": "completed",
        "children": children,
        "paired_difference_pots": paired,
        "game_mean_difference_pots": game_means,
        "equal_12_cell_mean_difference_pots": aggregate,
        "classification": verdict,
    }


def summarize_audit(
    own: dict[str, Any], children: list[dict[str, Any]]
) -> dict[str, Any]:
    """Independently compare all 24 forward-ledger roots with published own."""
    if len(children) != 8 or len(own["children"]) != 8:
        raise ArithmeticError("24-root independent grid incomplete")
    errors = []
    for prior, current in zip(own["children"], children, strict=True):
        if (
            prior["path_index"] != current["path_index"]
            or prior["policy_sha256"] != current["policy_sha256"]
            or set(prior["cells"]) != set(STYLES)
            or set(current["cells"]) != set(STYLES)
        ):
            raise ArithmeticError("independent audit source identity changed")
        for style in STYLES:
            a, b = prior["cells"][style], current["cells"][style]
            errors.append(abs(a["hero_return_chips"] - b["hero_return_chips"]))
            if (
                abs(a["terminal_mass"] - 1) > 1e-10
                or abs(b["terminal_mass"] - 1) > 1e-10
            ):
                raise ArithmeticError("independent probability mass changed")
    maximum = max(errors)
    if not maximum < 1e-9:
        raise ArithmeticError("strict independent 24-root tolerance failed")
    return {"status": "completed", "children": children, "maximum_error_chips": maximum}


def _child_rss(pid: int) -> int:
    completed = subprocess.run(
        ["ps", "-o", "rss=", "-p", str(pid)],
        text=True,
        capture_output=True,
        check=False,
    )
    if completed.returncode != 0 or not completed.stdout.strip():
        return 0
    return int(completed.stdout.strip()) * 1024


def child_grid(
    root: Path, stage: str, output: Path, started: float
) -> list[dict[str, Any]]:
    """Run exactly eight children once with whole-stage clock/RSS supervision."""
    cap = CAPS[stage]
    deadline = started + cap - (120 if stage in ("own", "audit") else 0)
    children: list[dict[str, Any]] = []
    for index in range(8):
        if time.perf_counter() >= deadline:
            raise TimeoutError("whole-stage child budget exhausted")
        command = [
            sys.executable,
            str(root / "scripts/study_high_spr_fixed_returns.py"),
            "child",
            stage,
            str(index),
            str(output),
        ]
        with (output / f"path{index:02}.log").open("w") as log:
            process = subprocess.Popen(
                command, cwd=root, stdout=log, stderr=subprocess.STDOUT
            )
            save_new(
                output / f"path{index:02}.started.json",
                {
                    "pid": process.pid,
                    "command": command,
                    "stage": stage,
                    "index": index,
                    "started_utc": datetime.now(UTC).isoformat(),
                    "output": str(output),
                },
            )
            try:
                while process.poll() is None:
                    if time.perf_counter() >= deadline:
                        raise TimeoutError("fixed whole-stage deadline reached")
                    if rss_bytes() >= MAX_RSS or _child_rss(process.pid) >= MAX_RSS:
                        raise MemoryError("strict parent/child RSS cap reached")
                    try:
                        process.wait(timeout=0.5)
                    except subprocess.TimeoutExpired:
                        pass
            except BaseException:
                process.kill()
                process.wait()
                raise
            if process.returncode:
                raise RuntimeError(
                    f"child {index} failed; retain its log and partial record"
                )
        child: dict[str, Any] = json.loads(
            (output / f"path{index:02}.json").read_bytes()
        )
        if child["status"] != "completed" or child["path_index"] != index:
            raise ArithmeticError("child completion record changed")
        children.append(child)
    return children


def run_stage(root: Path, stage: str, output: Path) -> None:
    """Run one registered stage; preserve any partial and never overwrite."""
    contract(root)
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    stage_prerequisites(root, stage, fingerprint)
    if (root / BASE / stage).exists():
        raise FileExistsError("published stage already exists; no duplicate attempt")
    started = time.perf_counter()
    output.mkdir(parents=True, exist_ok=False)
    save_new(
        output / "started.json",
        {
            "status": "running",
            "stage": stage,
            "head": head,
            "pid": os.getpid(),
            "command": sys.argv,
            "started_utc": datetime.now(UTC).isoformat(),
            "host": platform.node(),
            "python": sys.version,
            "executable": sys.executable,
            "output": str(output),
            "source_fingerprint": fingerprint,
            "cap_seconds": CAPS[stage],
            "deadline_epoch": time.time() + CAPS[stage],
            "rss_bytes_exclusive": MAX_RSS,
        },
    )
    try:
        if stage == "proof":
            # No real spot/policy may be opened in the fictional proof.
            from high_spr_fixed_returns.proof import fictional_proof

            result = fictional_proof()
        elif stage == "admission":
            profile = json.loads((root / BASE / "profile/result.json").read_bytes())
            result = forecast(profile)
            if result["status"] != "admitted":
                save_new(output / "result.json", result)
                raise ArithmeticError("conservative compute admission rejected")
        else:
            children = child_grid(root, stage, output, started)
            if stage == "profile":
                result = {"status": "completed", "children": children}
            elif stage == "own":
                result = summarize_own(children)
            else:
                own = json.loads((root / BASE / "own/result.json").read_bytes())
                result = summarize_audit(own, children)
        result.update(
            stage=stage,
            head=head,
            source_fingerprint=fingerprint,
            seconds=time.perf_counter() - started,
            peak_parent_rss_bytes=rss_bytes(),
        )
        if result["seconds"] >= CAPS[stage] or rss_bytes() >= MAX_RSS:
            raise TimeoutError("strict whole-stage clock/RSS gate failed")
        save_new(output / "result.json", result)
        archive(output, STATUS[stage], fingerprint)
    except BaseException as error:
        save_new(
            output / "failure.json",
            {
                "stage": stage,
                "head": head,
                "seconds": time.perf_counter() - started,
                "peak_parent_rss_bytes": rss_bytes(),
                "failure_type": type(error).__name__,
                "failure": str(error),
            },
        )
        raise
