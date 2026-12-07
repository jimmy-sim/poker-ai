"""Single-attempt, source-gated wet decision proof/profile/own stages."""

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

from high_spr_fixed_returns.core import STYLES as FROZEN_STYLES
from high_spr_fixed_returns.core import fixed_policy
from high_spr_fixed_returns.stages import archive, clean_head
from high_spr_fixed_returns.worker import MAX_RSS, rss_bytes, save_new
from river_generalization.gate import require_archive

from high_spr_wet_decisions.core import CHIP_TOLERANCE, decompose, rank_rows
from high_spr_wet_decisions.gate import require_source, source_fingerprint
from high_spr_wet_decisions.plan import BASE, INDICES, SPOTS, contract, load_saved

STAGES = ("proof", "profile", "admission", "own", "audit")
STATUS = {
    "proof": "proof_passed",
    "profile": "profile_published",
    "admission": "admitted",
    "own": "own_published",
    "audit": "audit_passed",
}
CAPS = {"proof": 180, "profile": 120, "admission": 30, "own": 900, "audit": 120}


def prerequisites(root: Path, stage: str, fingerprint: str) -> None:
    """Enforce separately published stages and the exact source receipt."""
    require_source(root)
    if stage not in STAGES:
        raise ValueError("unknown registered stage")
    for earlier in STAGES[: STAGES.index(stage)]:
        require_archive(root, root / BASE / earlier, STATUS[earlier], fingerprint)


def forecast(profile: dict[str, Any]) -> dict[str, Any]:
    """Apply the registered doubled four-load, six-cell, reserve bound."""
    children = profile["children"]
    if profile["status"] != "completed" or len(children) != 4:
        raise ArithmeticError("complete score-blind four-policy profile required")
    loads = [float(row["cold_load_seconds"]) for row in children]
    if any(not math.isfinite(load) or load < 0 for load in loads):
        raise ArithmeticError("invalid cold-load clock")
    if any(row["peak_rss_bytes"] >= MAX_RSS for row in children):
        raise MemoryError("profile child exceeded RSS cap")
    bound = 2 * (4 * max(loads) + 6 * 30) + 120
    return {
        "status": "admitted" if bound < 900 else "rejected",
        "maximum_child_cold_load_seconds": max(loads),
        "conservative_bound_seconds": bound,
        "strict_cap_seconds": 900,
    }


def fictional_proof() -> dict[str, Any]:
    """Prove the sign and telescoping arithmetic without real saved policies."""
    candidate = (0.75, 0.25)
    signed = (0.25, 0.75)
    seat_one_actions = (-5.0, 3.0)
    candidate_root = math.fsum(
        p * v for p, v in zip(candidate, seat_one_actions, strict=True)
    )
    signed_root = math.fsum(
        p * v for p, v in zip(signed, seat_one_actions, strict=True)
    )
    component = math.fsum(
        (d - s) * v for d, s, v in zip(candidate, signed, seat_one_actions, strict=True)
    )
    if (candidate_root, signed_root, component) != (-3.0, 1.0, -4.0):
        raise ArithmeticError("fictional seat-one difference changed")
    ranking = rank_rows([{"info": 0, "component_chips": component}])
    if ranking["unfavorable_rows_for_80_percent"] != 1:
        raise ArithmeticError("fictional ranking changed")
    return {
        "status": "completed",
        "candidate_root_chips": candidate_root,
        "signed_root_chips": signed_root,
        "component_chips": component,
        "terminal_mass": 1.0,
        "real_policy_opened": False,
    }


def _prior(root: Path) -> dict[str, Any]:
    data = contract(root)
    prior: dict[str, Any] = json.loads(
        (root / data["source_pins"]["prior_own_result"]["path"]).read_bytes()
    )
    return prior


def run_child(root: Path, stage: str, index: int) -> dict[str, Any]:
    """Profile one policy or diagnose one complete saved game pair."""
    if stage not in ("profile", "own"):
        raise ValueError("child outside profile/own stages")
    count = 4 if stage == "profile" else 2
    if index not in range(count):
        raise ValueError("outside fixed child index")
    started = time.perf_counter()
    if stage == "profile":
        historical = INDICES[index]
        tree, _, score = load_saved(root, historical, with_published_score=False)
        if score is not None:
            raise ArithmeticError("score-blind profile opened a result")
        return {
            "status": "completed",
            "stage": stage,
            "path_index": historical,
            "spot": tree.spot.name,
            "cold_load_seconds": time.perf_counter() - started,
            "peak_rss_bytes": rss_bytes(),
        }
    spot = SPOTS[index]
    signed_index, candidate_index = INDICES[2 * index : 2 * index + 2]
    tree, signed, _ = load_saved(root, signed_index)
    other, candidate, _ = load_saved(root, candidate_index)
    if (
        tree.spot.name != spot
        or other.spot.name != spot
        or tree.keys != other.keys
        or tree.menus != other.menus
        or tree.owners != other.owners
        or tree.children != other.children
        or tree.information != other.information
    ):
        raise ArithmeticError("saved pair tree/action mapping changed")
    prior = _prior(root)
    cells: dict[str, Any] = {}
    for style in FROZEN_STYLES:
        signed_full = fixed_policy(tree, signed, 1, style)
        candidate_full = fixed_policy(tree, candidate, 1, style)
        expected_signed = prior["children"][signed_index]["cells"][style][
            "hero_return_chips"
        ]
        expected_candidate = prior["children"][candidate_index]["cells"][style][
            "hero_return_chips"
        ]
        cells[style] = decompose(
            tree,
            candidate_full,
            signed_full,
            spot_name=spot,
            expected_candidate_chips=expected_candidate,
            expected_signed_chips=expected_signed,
        )
        if rss_bytes() >= MAX_RSS:
            raise MemoryError("strict child RSS cap reached during diagnosis")
    return {
        "status": "completed",
        "stage": stage,
        "spot": spot,
        "signed_path_index": signed_index,
        "candidate_path_index": candidate_index,
        "cells": cells,
        "seconds": time.perf_counter() - started,
        "peak_rss_bytes": rss_bytes(),
    }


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
    """Run exactly one sequential fixed grid with clock/RSS supervision."""
    count = 4 if stage == "profile" else 2
    deadline = started + CAPS[stage] - (120 if stage == "own" else 0)
    children = []
    for index in range(count):
        if time.perf_counter() >= deadline:
            raise TimeoutError("fixed child budget exhausted")
        command = [
            sys.executable,
            str(root / "scripts/study_high_spr_wet_decisions.py"),
            "child",
            stage,
            str(index),
            str(output),
        ]
        with (output / f"path{index:02}.log").open("x") as log:
            process = subprocess.Popen(
                command, cwd=root, stdout=log, stderr=subprocess.STDOUT
            )
            save_new(
                output / f"path{index:02}.started.json",
                {
                    "pid": process.pid,
                    "command": command,
                    "index": index,
                    "stage": stage,
                    "started_utc": datetime.now(UTC).isoformat(),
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
                    f"child {index} failed; retain log and partial record"
                )
        record: dict[str, Any] = json.loads(
            (output / f"path{index:02}.json").read_bytes()
        )
        if record["status"] != "completed":
            raise ArithmeticError("child completion record changed")
        children.append(record)
    return children


def summarize_own(children: list[dict[str, Any]]) -> dict[str, Any]:
    """Retain all six fixed cells while keeping the raw row archive separate."""
    if len(children) != 2 or [child["spot"] for child in children] != list(SPOTS):
        raise ArithmeticError("complete two-game grid required")
    summary: dict[str, Any] = {}
    for child in children:
        if set(child["cells"]) != set(FROZEN_STYLES):
            raise ArithmeticError("complete three-style grid required")
        summary[child["spot"]] = {
            style: {
                "difference_chips": cell["difference_chips"],
                "turn_chips": cell["street_components_chips"]["turn"],
                "river_chips": cell["street_components_chips"]["river"],
                "unfavorable_concentration": cell["ranking"][
                    "unfavorable_concentration"
                ],
            }
            for style, cell in child["cells"].items()
        }
    return {"status": "completed", "cells": summary}


def audit_rows(root: Path) -> dict[str, Any]:
    """Independently re-sum published new rows; never re-evaluate old roots."""
    prior = _prior(root)
    findings = []
    for index, spot in enumerate(SPOTS):
        path = root / BASE / "own" / f"path{index:02}.json"
        raw = path.read_bytes()
        child: dict[str, Any] = json.loads(raw)
        if child["status"] != "completed" or child["spot"] != spot:
            raise ArithmeticError("published diagnostic child identity changed")
        for style in FROZEN_STYLES:
            cell = child["cells"][style]
            rows = cell["rows"]
            if len({row["info"] for row in rows}) != len(rows):
                raise ArithmeticError("duplicate diagnostic information row")
            components = []
            for row in rows:
                reach = row["reach"]
                if reach:
                    values = row["conditional_action_values_chips"]
                    component = reach * math.fsum(
                        (d - s) * value
                        for d, s, value in zip(
                            row["candidate_probabilities"],
                            row["signed_probabilities"],
                            values,
                            strict=True,
                        )
                    )
                else:
                    component = 0.0
                if abs(component - row["component_chips"]) >= CHIP_TOLERANCE:
                    raise ArithmeticError("stored decision component changed")
                components.append(component)
            total = math.fsum(components)
            turns = math.fsum(
                row["component_chips"] for row in rows if row["street"] == "turn"
            )
            rivers = math.fsum(
                row["component_chips"] for row in rows if row["street"] == "river"
            )
            expected = (
                prior["children"][child["candidate_path_index"]]["cells"][style][
                    "hero_return_chips"
                ]
                - prior["children"][child["signed_path_index"]]["cells"][style][
                    "hero_return_chips"
                ]
            )
            if (
                max(
                    abs(total - expected),
                    abs(turns + rivers - expected),
                    abs(total - cell["difference_chips"]),
                )
                >= CHIP_TOLERANCE
            ):
                raise ArithmeticError("published row totals fail immutable own target")
            if rank_rows(rows) != cell["ranking"]:
                raise ArithmeticError("published all-row ranking changed")
            findings.append(
                {
                    "spot": spot,
                    "style": style,
                    "sum_chips": total,
                    "turn_chips": turns,
                    "river_chips": rivers,
                    "published_own_difference_chips": expected,
                    "raw_sha256": hashlib.sha256(raw).hexdigest(),
                }
            )
    return {"status": "completed", "cells": findings}


def run_stage(root: Path, stage: str, output: Path) -> None:
    """Execute one ordered stage and retain partial/failure records."""
    contract(root)
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    prerequisites(root, stage, fingerprint)
    if (root / BASE / stage).exists() or output.exists():
        raise FileExistsError("registered stage already exists")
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
            "cap_seconds": CAPS[stage],
            "deadline_epoch": time.time() + CAPS[stage],
            "rss_bytes_exclusive": MAX_RSS,
            "source_fingerprint": fingerprint,
        },
    )
    try:
        if stage == "proof":
            result = fictional_proof()
        elif stage == "admission":
            profile = json.loads((root / BASE / "profile/result.json").read_bytes())
            result = forecast(profile)
            if result["status"] != "admitted":
                save_new(output / "result.json", result)
                raise ArithmeticError("conservative compute admission rejected")
        elif stage in ("profile", "own"):
            children = child_grid(root, stage, output, started)
            result = (
                {"status": "completed", "children": children}
                if stage == "profile"
                else summarize_own(children)
            )
        else:
            result = audit_rows(root)
        result.update(
            {
                "stage": stage,
                "head": head,
                "source_fingerprint": fingerprint,
                "seconds": time.perf_counter() - started,
                "peak_parent_rss_bytes": rss_bytes(),
            }
        )
        if result["seconds"] >= CAPS[stage] or rss_bytes() >= MAX_RSS:
            raise TimeoutError("strict whole-stage time/RSS gate failed")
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
