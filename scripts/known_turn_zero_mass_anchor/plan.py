"""Bind the published fallback intervention to immutable known inputs."""

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

from known_turn_late_window.plan import GAMES, PATHS
from known_turn_streaming_preflight.gate import source_fingerprint as parent_source

CONFIG = Path("configs/known-turn-zero-mass-anchor.json")
PROTOCOL = Path("docs/known-turn-zero-mass-anchor.md")
CONFIG_SHA256 = "2beafcaa308bada08b8f31b9321cd56c59d2b87b29938762a67a42766089783c"
PROTOCOL_SHA256 = "eaecff1ee95f066da72bcd9e3ed18968d2efbf964192d82e816dce5205ae6b9d"
PROTOCOL_COMMIT = "d376b92ee5f39d41b3bcbbbd7d6f3a4b06842485"
PARENT_MERGE = "96cc2250089bfb9f9f2a7fa065cb2c06d1178fb7"
PARENT_FINGERPRINT = "5e83fc16da648c3ed15fb4dc5932ee6d7724f93902049416a7a1289c5e024ae3"


def digest(path: Path) -> str:
    """SHA-256 of a prospectively pinned input file."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def contract(root: Path) -> dict[str, Any]:
    """Reject changed protocol, inputs, fixed arms, thresholds or caps."""
    if (
        digest(root / CONFIG) != CONFIG_SHA256
        or digest(root / PROTOCOL) != PROTOCOL_SHA256
    ):
        raise ArithmeticError("published zero-mass anchor protocol changed")
    for path in (CONFIG, PROTOCOL):
        committed = subprocess.check_output(
            ["git", "show", f"{PROTOCOL_COMMIT}:{path.as_posix()}"], cwd=root
        )
        if committed != (root / path).read_bytes():
            raise ArithmeticError("zero-mass anchor protocol differs from publication")
    data: dict[str, Any] = json.loads((root / CONFIG).read_bytes())
    compute = data["compute"]
    gates = data["gates"]
    if (
        data["issue"] != 4
        or data["parent_merge"] != PARENT_MERGE
        or data["parent_source_fingerprint"] != PARENT_FINGERPRINT
        or data["seeds"] != [0]
        or len(data["inputs"]) != 4
        or data["no_default_promotion"] is not True
        or compute["own_cap_seconds"] != 900
        or compute["audit_cap_seconds"] != 900
        or compute["strict_child_rss_bytes"] != 1_500_000_000
        or compute["own_internal_stop_seconds"] != 780
        or compute["own_forecast_seconds"] != 412.92
        or compute["audit_forecast_seconds"] != 326.324
        or gates["absolute_final_fraction_max"] != 0.01
        or gates["worst_final_fraction_max"] != 0.025
        or gates["improvement_fraction_max"] != -0.001
        or gates["remaining_regression_fraction_max"] != 0.001
        or gates["at_least_improved"] != 3
        or gates["require_both_controls"] is not True
        or gates["positive_row_bitwise_unanchored_identity_required"] is not True
        or gates["zero_row_bitwise_whole_identity_required"] is not True
        or gates["reference_error_chips_strict_max"] != 1e-9
        or parent_source(root) != PARENT_FINGERPRINT
    ):
        raise ArithmeticError("fixed zero-mass anchor question changed")
    for name, expected in data["pins"].items():
        if digest(root / name) != expected:
            raise ArithmeticError(f"pinned fallback input changed: {name}")
    for game, index, row in zip(GAMES, PATHS, data["inputs"], strict=True):
        if (
            row["game"] != game
            or row["source_path_index"] != index
            or row["seed"] != 0
            or row["actual_work"] != 40_205_562
            or digest(root / row["unanchored_policy_file"])
            != row["unanchored_file_sha256"]
        ):
            raise ArithmeticError("fixed fallback game or policy changed")
    if subprocess.run(
        ["git", "merge-base", "--is-ancestor", PARENT_MERGE, "HEAD"],
        cwd=root,
        check=False,
    ).returncode:
        raise ArithmeticError("PR124 merge absent from fallback ancestry")
    return data
