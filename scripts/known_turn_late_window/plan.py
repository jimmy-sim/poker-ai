"""Bind one published late-window question to immutable saved mass bytes."""

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

from known_turn_clipped_transfer.plan import context as prior_context

from poker_ai.postflop.controlled_scoring import ScoringContext

CONFIG = Path("configs/known-turn-late-window-readout.json")
PROTOCOL = Path("docs/known-turn-late-window-readout.md")
CONFIG_SHA256 = "039ca075d9ec3cdfb46edb2ebb6439b1635e47dc0546ab3c4cb23c49e7d6e656"
PROTOCOL_SHA256 = "3e8e8b4960da23ddaf01869b1b54253d931f0acfc7d163ad40625eb77ce8b333"
PROTOCOL_COMMIT = "0e71f2ce8cda80a35e57e128db2e95d4620ae912"
PARENT_MERGE = "218b35d34c64fc3b233d1e25ae2d7d3fa8744cce"
GAMES = (
    "collision_medium_dry_oop_a",
    "collision_medium_wet_oop_a",
    "collision_medium_dry_oop_b",
    "collision_medium_wet_oop_b",
)
PATHS = (1, 3, 5, 7)
ARM = "signed_full_exact_turn_river"
PRIOR = Path("results/known-turn-collision-medium-transfer/own/study")


def digest(path: Path) -> str:
    """Hash exact input bytes without constructing or scoring a policy."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def folder(root: Path, index: int) -> Path:
    """Resolve one prospectively fixed PR116 source path."""
    if index not in PATHS:
        raise ValueError("unregistered signed path")
    return root / PRIOR / f"path{index:02d}"


def contract(root: Path) -> dict[str, Any]:
    """Require published protocol and every saved control/mass prerequisite."""
    if (
        digest(root / CONFIG) != CONFIG_SHA256
        or digest(root / PROTOCOL) != PROTOCOL_SHA256
    ):
        raise ArithmeticError("prospective late-window bytes changed")
    for path in (CONFIG, PROTOCOL):
        committed = subprocess.check_output(
            ["git", "show", f"{PROTOCOL_COMMIT}:{path.as_posix()}"], cwd=root
        )
        if committed != (root / path).read_bytes():
            raise ArithmeticError("late-window protocol differs from Git publication")
    data: dict[str, Any] = json.loads((root / CONFIG).read_bytes())
    if (
        data["issue"] != 4
        or data["known_games"] != list(GAMES)
        or len(data["inputs"]) != 4
        or data["no_new_training"] is not True
        or data["no_new_seed"] is not True
        or data["work"]["prefix_actual"] != 10_117_956
        or data["work"]["final_actual"] != 40_205_562
        or data["selection"]["window_rule"]
        != "only the first 10m crossing to final 40m crossing; no cutoff search"
        or data["compute"]["own_cap_seconds"] != 900
        or data["compute"]["audit_cap_seconds"] != 900
        or data["compute"]["strict_worker_rss_bytes"] != 1_500_000_000
        or data["native"]["maximum_scalar_error_chips"] != 1e-9
        or data["no_default_promotion"] is not True
    ):
        raise ArithmeticError("fixed late-window question changed")
    for name, expected in data["pins"].items():
        if digest(root / name) != expected:
            raise ArithmeticError(f"pinned late-window prerequisite changed: {name}")
    for game, index, item in zip(GAMES, PATHS, data["inputs"], strict=True):
        if (
            item["game"] != game
            or item["path_index"] != index
            or item["arm"] != ARM
            or item["seed"] != 0
            or item["prefix_label"] != 10_000_000
            or item["prefix_actual_work"] != 10_117_956
            or item["final_label"] != 40_000_000
            or item["final_actual_work"] != 40_205_562
            or set(item["files"])
            != {
                "summary.json",
                "events.jsonl",
                "10000000-linear-mass.json.gz",
                "40000000-linear-mass.json.gz",
                "40000000-linear_average.json.gz",
            }
        ):
            raise ArithmeticError("fixed signed path changed")
        for name, expected in item["files"].items():
            if digest(folder(root, index) / name) != expected:
                raise ArithmeticError("saved signed path file changed")
    if subprocess.run(
        ["git", "merge-base", "--is-ancestor", PARENT_MERGE, "HEAD"],
        cwd=root,
        check=False,
    ).returncode:
        raise ArithmeticError("PR122 merge missing from late-window ancestry")
    return data


def context(root: Path, game: str) -> ScoringContext:
    """Reuse the pinned exact-turn restricted game without changing it."""
    if game not in GAMES:
        raise ValueError("outside fixed four-game set")
    contract(root)
    return prior_context(root, game)
