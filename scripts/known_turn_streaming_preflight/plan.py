"""Bind a resource-only question to its published protocol and old inputs."""

import json
import subprocess
from pathlib import Path
from typing import Any

from known_turn_late_window.gate import source_fingerprint as parent_fingerprint
from known_turn_late_window.plan import GAMES, PATHS, digest
from known_turn_late_window.plan import contract as parent_contract

CONFIG = Path("configs/known-turn-streaming-preflight.json")
PROTOCOL = Path("docs/known-turn-streaming-preflight.md")
CONFIG_SHA256 = "09d0172fbd052e9c66b5a6b7f98fcc5e1a06e93df502d1f875b578441704485c"
PROTOCOL_SHA256 = "742d17cd8c03200b4846b2b9d3f5a05d3c9f37be46224fc63fd7267e7b9b79cf"
PROTOCOL_COMMIT = "f843a7fb6e9e3f9167d2e37fabc5f2195e28445f"
PARENT_MERGE = "0328c8a48bf4e65c88ea12330f567d43dc061eca"
PARENT_FINGERPRINT = "5cbe18bfd34ec28a94afdd417b8185dd7d3c7852378cce6de34124bf0a050345"


def contract(root: Path) -> dict[str, Any]:
    """Require fixed known cases, protocol bytes and historical source pins."""
    if (
        digest(root / CONFIG) != CONFIG_SHA256
        or digest(root / PROTOCOL) != PROTOCOL_SHA256
    ):
        raise ArithmeticError("prospective serial resource protocol changed")
    for path in (CONFIG, PROTOCOL):
        published = subprocess.check_output(
            ["git", "show", f"{PROTOCOL_COMMIT}:{path.as_posix()}"], cwd=root
        )
        if published != (root / path).read_bytes():
            raise ArithmeticError("serial resource protocol differs from publication")
    data: dict[str, Any] = json.loads((root / CONFIG).read_bytes())
    compute = data["compute"]
    if (
        data["issue"] != 4
        or data["parent_merge"] != PARENT_MERGE
        or data["source_parent_fingerprint"] != PARENT_FINGERPRINT
        or data["known_games"] != list(GAMES)
        or len(data["inputs"]) != 4
        or [row["source_path_index"] for row in data["inputs"]] != list(PATHS)
        or any(row["seed"] != 0 for row in data["inputs"])
        or any(row["prefix_actual_work"] != 10_117_956 for row in data["inputs"])
        or any(row["final_actual_work"] != 40_205_562 for row in data["inputs"])
        or not all(
            data[key] is True
            for key in (
                "no_training",
                "no_candidate_strength_score",
                "no_reference",
                "no_partial_policy_selection",
            )
        )
        or compute["proof_cap_seconds"] != 180
        or compute["admission_cap_seconds"] != 180
        or compute["whole_cap_seconds"] != 900
        or compute["inside_cap_reserve_seconds"] != 120
        or compute["internal_stop_seconds"] != 780
        or compute["strict_child_rss_bytes"] != 1_500_000_000
        or compute["prior_upward_seconds"] != 101.611
        or compute["strict_forecast_seconds"] != 526.444
        or data["no_default_promotion"] is not True
    ):
        raise ArithmeticError("fixed serial resource question changed")
    for game, item in zip(GAMES, data["inputs"], strict=True):
        if item["game"] != game:
            raise ArithmeticError("serial known-game order changed")
    for name, expected in data["pins"].items():
        if digest(root / name) != expected:
            raise ArithmeticError(f"pinned serial resource input changed: {name}")
    if parent_fingerprint(root) != PARENT_FINGERPRINT:
        raise ArithmeticError("historical PR123 source changed")
    parent = parent_contract(root)
    if [row["game"] for row in parent["inputs"]] != list(GAMES):
        raise ArithmeticError("parent signed path contract changed")
    if subprocess.run(
        ["git", "merge-base", "--is-ancestor", PARENT_MERGE, "HEAD"],
        cwd=root,
        check=False,
    ).returncode:
        raise ArithmeticError("PR123 failure merge absent from ancestry")
    return data
