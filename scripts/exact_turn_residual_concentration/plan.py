"""Frozen eight-policy diagnostic input and protocol contract."""

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

CONFIG = Path("configs/exact-turn-residual-concentration.json")
PROTOCOL = Path("docs/exact-turn-residual-concentration.md")
CONFIG_SHA256 = "d3fef2e88611296bcc919c9e07406e9276c1a7afa4e67c3fa7da0a0511626630"
PROTOCOL_SHA256 = "8f4ca9f59f005692f58dd27ff70fb220926ed845cce04d6349dd0ff2bbb9e7a2"
PROTOCOL_COMMIT = "d3a11120190f4b62781b908c3d560d77f3f3e959"
GAMES = (
    "collision_medium_dry_oop_a",
    "collision_medium_wet_oop_a",
    "collision_medium_dry_oop_b",
    "collision_medium_wet_oop_b",
)
ARMS = ("signed_full_exact_turn_river", "clipped_full_exact_turn_river")
PARENT_MERGE = "ae8f88679098e040ef30855f7f9fa4fcb88aaba8"


def digest(path: Path) -> str:
    """SHA-256 of exact local bytes."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def contract(root: Path) -> dict[str, Any]:
    """Bind all saved policies and analysis rules to the published plan."""
    if (
        digest(root / CONFIG) != CONFIG_SHA256
        or digest(root / PROTOCOL) != PROTOCOL_SHA256
    ):
        raise ArithmeticError("prospective diagnostic bytes changed")
    for path in (CONFIG, PROTOCOL):
        published = subprocess.check_output(
            ["git", "show", f"{PROTOCOL_COMMIT}:{path.as_posix()}"], cwd=root
        )
        if (root / path).read_bytes() != published:
            raise ArithmeticError("diagnostic protocol differs from Git publication")
    data: dict[str, Any] = json.loads((root / CONFIG).read_bytes())
    if (
        data["issue"] != 4
        or data["known_games"] != list(GAMES)
        or len(data["inputs"]) != 8
        or data["selection"]["top_k"] != 5
        or data["selection"]["all_strata"] != 16
        or data["selection"]["max_selections"] != 80
        or data["classification"]["threshold"] != 0.5
        or data["classification"]["concentrated_min_count"] != 4
        or data["classification"]["diffuse_max_count"] != 1
        or data["tolerances"] != {"row_sum_chips": 1e-9, "legal_normalization": 1e-12}
        or data["compute"]["trace_cap_seconds"] != 900
        or data["compute"]["strict_worker_rss_bytes"] != 1_500_000_000
        or data["no_new_training"] is not True
        or data["no_new_policy"] is not True
        or data["no_new_reference_output"] is not True
    ):
        raise ArithmeticError("fixed eight-policy diagnostic plan changed")
    for filename, expected in data["pins"].items():
        if digest(root / filename) != expected:
            raise ArithmeticError(f"pinned prerequisite changed: {filename}")
    for i, game in enumerate(GAMES):
        for j, arm in enumerate(ARMS):
            row = data["inputs"][2 * i + j]
            if (
                row["game"] != game
                or row["arm"] != arm
                or row["seed"] != 0
                or row["work_label"] != 40_000_000
                or row["actual_node_work"] != 40_205_562
                or digest(root / row["policy"]) != row["policy_file_sha256"]
                or digest(root / row["summary"]) != row["summary_sha256"]
            ):
                raise ArithmeticError("fixed saved policy input changed")
    if subprocess.run(
        ["git", "merge-base", "--is-ancestor", PARENT_MERGE, "HEAD"],
        cwd=root,
        check=False,
    ).returncode:
        raise ArithmeticError("negative PR121 merge absent from ancestry")
    return data
