"""Bind the published four-case high-SPR 80m development comparison."""

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

from dcfr_high_spr_physical_transfer.gate import (
    source_fingerprint as physical_source_fingerprint,
)
from dcfr_high_spr_physical_transfer.plan import context as physical_context
from known_turn_collision_medium_transfer.gate import (
    source_fingerprint as signed_fingerprint,
)
from known_turn_standard_dcfr.gate import source_fingerprint as dcfr_fingerprint
from turn_exact_transfer.learning import PathSpec

from poker_ai.postflop.controlled_scoring import ScoringContext

CONFIG = Path("configs/dcfr-high-spr-80m.json")
PROTOCOL = Path("docs/dcfr-high-spr-80m.md")
PROTOCOL_COMMIT = "337213616ee38c25669c978416d5abfe293868ad"
PARENT = "a1e268d37b05ac0c7cc6fc4fbf274e8ef72729c4"
CONTROL = "historical_signed_linear_control"
CANDIDATE = "historical_dcfr_isolated_accounting_candidate"
GAMES = ("high_dry_oop_a", "high_wet_ip_a", "high_dry_oop_b", "high_wet_ip_b")
LABELS = (40_000_000, 80_000_000)
PROFILE_WORK = 5_000_000
MAX_RSS = 1_500_000_000


def digest(path: Path) -> str:
    """Return a prerequisite file's SHA-256, rejecting a missing file."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def paths() -> tuple[PathSpec, ...]:
    """Return the fixed control/candidate order for all four known cases."""
    return tuple(
        PathSpec(index, game, arm)
        for index, (game, arm) in enumerate(
            (game, arm) for game in GAMES for arm in (CONTROL, CANDIDATE)
        )
    )


def contract(root: Path) -> dict[str, Any]:
    """Require immutable published protocol, inputs, evidence and source pins."""
    for path in (CONFIG, PROTOCOL):
        published = subprocess.check_output(
            ["git", "show", f"{PROTOCOL_COMMIT}:{path.as_posix()}"], cwd=root
        )
        if (root / path).read_bytes() != published:
            raise ArithmeticError("80m high-SPR protocol differs from publication")
    data: dict[str, Any] = json.loads((root / CONFIG).read_bytes())
    training = data["training"]
    gates = data["compute"]
    if (
        data["schema_version"] != 1
        or data["issue"] != 4
        or data["parent_merge"] != PARENT
        or [row["name"] for row in data["inputs"]] != list(GAMES)
        or training["arms"] != [CONTROL, CANDIDATE]
        or training["game_order"] != list(GAMES)
        or training["worker_0"] != "four_controls_in_game_order"
        or training["worker_1"] != "four_candidates_in_game_order"
        or training["work_labels"] != list(LABELS)
        or training["readouts"] != ["current", "average"]
        or training["seed_metadata"] != 0
        or training["stochastic_rng_used"] is not False
        or training["fresh_uniform_t1"] is not True
        or training["full_expected_traversal"] is not True
        or training["actual_pair_work_equal"] is not True
        or training["replay_probability_error_max_inclusive"] != 1e-9
        or training["replay_scalar_error_chips_max_inclusive"] != 1e-9
        or gates["proof_whole_cap_seconds"] != 180
        or gates["profile_paths"] != 24
        or gates["profile_repeats_each_path"] != 3
        or gates["profile_work_label"] != PROFILE_WORK
        or gates["profile_whole_cap_seconds"] != 900
        or gates["own_whole_cap_seconds"] != 7200
        or gates["reference_whole_cap_seconds"] != 900
        or gates["report_whole_cap_seconds"] != 3600
        or gates["worker_rss_bytes_exclusive"] != MAX_RSS
        or gates["failure_save_seconds_inside_each_cap"] != 120
        or data["reference"]["version"] != "2.0.2"
        or data["reference"]["comparison_only"] is not True
        or data["reference"]["scalar_error_chips_exclusive"] != 1e-9
        or data["acceptance"]["default_promotion"] is not False
        or data["historical_source_fingerprints"]
        != {
            "signed_control": signed_fingerprint(root),
            "dcfr_candidate": dcfr_fingerprint(root),
            "pr141_isolated_source": physical_source_fingerprint(root),
        }
    ):
        raise ArithmeticError("fixed 80m high-SPR contract changed")
    for row in data["inputs"]:
        if digest(root / row["path"]) != row["sha256"]:
            raise ArithmeticError("frozen high-SPR input changed: " + row["path"])
    for path, expected in data["pinned_sha256"].items():
        if digest(root / path) != expected:
            raise ArithmeticError("pinned high-SPR evidence changed: " + path)
    return data


def context(root: Path, game: str) -> ScoringContext:
    """Rebuild the exact PR #141 game under its original pinned safeguards."""
    contract(root)
    if game not in GAMES:
        raise ValueError("outside fixed high-SPR 80m cases")
    return physical_context(root, game)
