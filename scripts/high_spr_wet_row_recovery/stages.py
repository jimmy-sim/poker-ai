"""Single-attempt, published-stage operator for saved-row recovery."""

from __future__ import annotations

import gzip
import hashlib
import json
import math
import os
import platform
import resource
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from river_generalization.gate import require_archive

from high_spr_wet_row_recovery.core import audit_cell, compress_exact, rank_rows
from high_spr_wet_row_recovery.gate import require_source, source_fingerprint
from high_spr_wet_row_recovery.plan import (
    BASE,
    CHILD_INDICES,
    SPOTS,
    STYLES,
    contract,
    digest,
)

STAGES = ("proof", "profile", "admission", "compressed", "audit")
STATUSES = {
    "proof": "proof_passed",
    "profile": "profile_published",
    "admission": "admitted",
    "compressed": "compressed_published",
    "audit": "audit_passed",
}
CAPS = {"proof": 120, "profile": 120, "admission": 30, "compressed": 600, "audit": 120}
MAX_RSS = 1_500_000_000


def rss_bytes() -> int:
    """macOS ru_maxrss reports bytes for this process."""
    return int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)


def save_new(path: Path, value: dict[str, Any]) -> None:
    with path.open("x") as stream:
        json.dump(value, stream, indent=2, sort_keys=True)
        stream.write("\n")


def seal(output: Path, status: str, fingerprint: str) -> None:
    files = sorted(path for path in output.iterdir() if path.is_file())
    save_new(
        output / "manifest.json",
        {
            "status": status,
            "source_fingerprint": fingerprint,
            "files": [
                {
                    "file": path.name,
                    "bytes": path.stat().st_size,
                    "sha256": digest(path),
                }
                for path in files
            ],
        },
    )


def prerequisites(root: Path, stage: str, fingerprint: str) -> None:
    """Require published exact source and all earlier stage archives."""
    require_source(root)
    if stage not in STAGES:
        raise ValueError("unregistered recovery stage")
    for earlier in STAGES[: STAGES.index(stage)]:
        require_archive(root, root / BASE / earlier, STATUSES[earlier], fingerprint)


def fictional_proof() -> dict[str, Any]:
    """Check sign, ranking and unreachable handling without saved data."""
    row: dict[str, Any] = {
        "info": 0,
        "street": "turn",
        "hand": ["3c", "3d"],
        "board": ["2c", "2d", "2h", "2s"],
        "actions": [
            {"code": 1, "kind": "check", "amount": None},
            {"code": 2, "kind": "raise_to", "amount": 12},
        ],
        "candidate_probabilities": [0.75, 0.25],
        "signed_probabilities": [0.25, 0.75],
        "reach": 1.0,
        "conditional_action_values_chips": [-5.0, 3.0],
        "component_chips": -4.0,
    }
    cell: dict[str, Any] = {
        "rows": [row],
        "candidate_chips": -3.0,
        "signed_chips": 1.0,
        "difference_chips": -4.0,
        "difference_initial_pots": -1.0,
        "component_sum_chips": -4.0,
        "street_components_chips": {"turn": -4.0, "river": 0.0},
        "favorable_chips": 0.0,
        "unfavorable_chips": -4.0,
        "reached_rows": 1,
        "nonzero_rows": 1,
        "terminal_mass_candidate": 1.0,
        "terminal_mass_signed": 1.0,
        "ranking": rank_rows([row]),
    }
    audited = audit_cell(cell, expected_signed=1.0, expected_candidate=-3.0)
    if audited["ranking"]["unfavorable_rows_for_80_percent"] != 1:
        raise ArithmeticError("fictional all-row ranking failed")
    return {
        "status": "completed",
        "component_chips": audited["difference_chips"],
        "real_saved_row_parsed": False,
    }


def score_blind_profile(root: Path) -> dict[str, Any]:
    """Time only full-file streaming hashes; never parse a decision value."""
    data = contract(root)
    children = []
    for key in data["file_order"]:
        pin = data["source_pins"][key]
        started = time.perf_counter()
        actual = digest(root / pin["path"])
        seconds = time.perf_counter() - started
        if actual != pin["sha256"]:
            raise ArithmeticError("score-blind pinned file changed")
        children.append(
            {
                "pin": key,
                "full_file_read_seconds": seconds,
                "bytes": (root / pin["path"]).stat().st_size,
                "sha256": actual,
                "peak_parent_rss_bytes": rss_bytes(),
            }
        )
    return {"status": "completed", "children": children, "real_saved_row_parsed": False}


def forecast(profile: dict[str, Any]) -> dict[str, Any]:
    """Apply fixed doubled two-read, six-cell and reserve bound."""
    children = profile["children"]
    if profile["status"] != "completed" or len(children) != 2:
        raise ArithmeticError("complete score-blind two-file profile required")
    reads = [float(row["full_file_read_seconds"]) for row in children]
    if any(not math.isfinite(value) or value < 0 for value in reads):
        raise ArithmeticError("invalid full-file read clock")
    if any(row["peak_parent_rss_bytes"] >= MAX_RSS for row in children):
        raise MemoryError("score-blind profile exceeded RSS cap")
    bound = 2 * (2 * max(reads) + 6 * 30) + 120
    return {
        "status": "admitted" if bound < 600 else "rejected",
        "maximum_full_file_read_seconds": max(reads),
        "conservative_bound_seconds": bound,
        "strict_cap_seconds": 600,
    }


def compress_saved(root: Path, output: Path, started: float) -> dict[str, Any]:
    """Make only two exact gzip copies, with an inside-cap save reserve."""
    data = contract(root)
    copies = []
    for index, key in enumerate(data["file_order"]):
        if time.perf_counter() - started >= 480:
            raise TimeoutError("compression save reserve reached")
        pin = data["source_pins"][key]
        raw = root / pin["path"]
        failure_row = json.loads(
            (root / data["source_pins"]["prior_failure"]["path"]).read_bytes()
        )["raw"][index]
        if failure_row["path"] != pin["path"] or failure_row["sha256"] != pin["sha256"]:
            raise ArithmeticError("saved failure record and source pin disagree")
        expected_size = int(failure_row["bytes"])
        target = output / f"path{index:02}.json.gz"
        metadata = compress_exact(raw, target, expected_size, pin["sha256"])
        metadata["path_index"] = index
        metadata["original_path"] = pin["path"]
        copies.append(metadata)
        if rss_bytes() >= MAX_RSS:
            raise MemoryError("compression strict RSS cap reached")
        if time.perf_counter() - started >= 480:
            raise TimeoutError("compression save reserve reached")
    return {"status": "completed", "copies": copies, "original_files_untouched": True}


def audit_saved(root: Path) -> dict[str, Any]:
    """Read published gzip copies only; do not evaluate a poker tree."""
    data = contract(root)
    prior: dict[str, Any] = json.loads(
        (root / data["source_pins"]["pr175_own_result"]["path"]).read_bytes()
    )
    own: dict[str, Any] = json.loads(
        (root / data["source_pins"]["prior_own_result"]["path"]).read_bytes()
    )
    compression: dict[str, Any] = json.loads(
        (root / BASE / "compressed/result.json").read_bytes()
    )
    if len(compression["copies"]) != 2:
        raise ArithmeticError("incomplete published compressed file set")
    games: dict[str, Any] = {}
    for index, spot in enumerate(SPOTS):
        pin = data["source_pins"][data["file_order"][index]]
        copy = compression["copies"][index]
        if (
            copy["path_index"] != index
            or copy["original_path"] != pin["path"]
            or copy["raw_sha256"] != pin["sha256"]
            or copy["recovered_sha256"] != pin["sha256"]
        ):
            raise ArithmeticError("published compressed file identity changed")
        with gzip.open(
            root / BASE / "compressed" / f"path{index:02}.json.gz", "rb"
        ) as stream:
            raw = stream.read()
        if (
            len(raw) != copy["raw_bytes"]
            or hashlib.sha256(raw).hexdigest() != pin["sha256"]
        ):
            raise ArithmeticError("published gzip does not reproduce pinned raw")
        child: dict[str, Any] = json.loads(raw)
        signed_index, candidate_index = CHILD_INDICES[index]
        if (
            child["status"] != "completed"
            or child["spot"] != spot
            or child["signed_path_index"] != signed_index
            or child["candidate_path_index"] != candidate_index
            or set(child["cells"]) != set(STYLES)
        ):
            raise ArithmeticError("saved child identity or six-cell grid changed")
        games[spot] = {}
        for style in STYLES:
            expected_signed = prior["children"][signed_index]["cells"][style][
                "hero_return_chips"
            ]
            expected_candidate = prior["children"][candidate_index]["cells"][style][
                "hero_return_chips"
            ]
            result = audit_cell(
                child["cells"][style],
                expected_signed=expected_signed,
                expected_candidate=expected_candidate,
            )
            prior_summary = own["cells"][spot][style]
            for key, value in (
                ("difference_chips", result["difference_chips"]),
                ("turn_chips", result["turn_chips"]),
                ("river_chips", result["river_chips"]),
            ):
                if abs(value - prior_summary[key]) >= 1e-9:
                    raise ArithmeticError(
                        "stored row audit differs from PR #177 own summary"
                    )
            games[spot][style] = result
    return {
        "status": "completed",
        "games": games,
        "prior_pr177_classification": "inconclusive_archive_gate_unchanged",
        "prior_pr175_classification": "return_negative_unaudited_unchanged",
        "tree_roots_recomputed": False,
        "policy_loaded": False,
    }


def run_stage(root: Path, stage: str, output: Path) -> None:
    """Run one stage, retaining every partial and source-bound failure."""
    contract(root)
    head = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=root, text=True
    ).strip()
    if subprocess.check_output(["git", "status", "--porcelain"], cwd=root):
        raise ArithmeticError("stage requires clean exact source")
    fingerprint = source_fingerprint(root)
    prerequisites(root, stage, fingerprint)
    if (root / BASE / stage).exists() or output.exists():
        raise FileExistsError("registered recovery stage already exists")
    started = time.perf_counter()
    output.mkdir(parents=True, exist_ok=False)
    save_new(
        output / "started.json",
        {
            "status": "running",
            "stage": stage,
            "head": head,
            "source_fingerprint": fingerprint,
            "pid": os.getpid(),
            "command": sys.argv,
            "started_utc": datetime.now(UTC).isoformat(),
            "host": platform.node(),
            "python": sys.version,
            "executable": sys.executable,
            "cap_seconds": CAPS[stage],
            "rss_bytes_strict": MAX_RSS,
        },
    )
    try:
        if stage == "proof":
            result = fictional_proof()
        elif stage == "profile":
            result = score_blind_profile(root)
        elif stage == "admission":
            profile = json.loads((root / BASE / "profile/result.json").read_bytes())
            result = forecast(profile)
            if result["status"] != "admitted":
                save_new(output / "result.json", result)
                raise ArithmeticError("conservative recovery forecast rejected")
        elif stage == "compressed":
            result = compress_saved(root, output, started)
        else:
            result = audit_saved(root)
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
        seal(output, STATUSES[stage], fingerprint)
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
