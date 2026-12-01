"""Bind the published two-game high-SPR accounting transfer protocol."""

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

from known_turn_collision_medium_transfer.gate import (
    source_fingerprint as signed_fingerprint,
)
from known_turn_standard_dcfr.gate import source_fingerprint as dcfr_fingerprint
from river_strength.representation import build_river_candidate
from turn_exact_transfer.learning import PathSpec
from turn_exact_transfer.representation import exact_turn_candidate

from poker_ai.abstraction.model import CardAbstraction
from poker_ai.postflop.controlled_scoring import ScoringContext
from poker_ai.postflop.game import load_spot
from poker_ai.postflop.matrix import recall_violations
from poker_ai.postflop.river_distinctions import river_mask
from poker_ai.postflop.tree import SpotTree

CONFIG = Path("configs/dcfr-high-spr-accounting-transfer.json")
PROTOCOL = Path("docs/dcfr-high-spr-accounting-transfer.md")
PROTOCOL_COMMIT = "9ccf31391fbd9f07d6e37470c777bbc7b5691b81"
PARENT = "197b7eecb72f0a629601ff5eff7e89c84de6fd57"
CONTROL = "historical_signed_linear_control"
CANDIDATE = "historical_dcfr_isolated_accounting_candidate"
GAMES = ("dry_high_oop", "wet_high_ip")
LABELS = (20_000_000, 40_000_000)
PROFILE_WORK = 5_000_000
MAX_RSS = 1_500_000_000


def digest(path: Path) -> str:
    """SHA-256 of one pinned prerequisite byte input."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def paths() -> tuple[PathSpec, ...]:
    """Control then candidate in the frozen two-game order."""
    return tuple(
        PathSpec(index, game, arm)
        for index, (game, arm) in enumerate(
            (game, arm) for game in GAMES for arm in (CONTROL, CANDIDATE)
        )
    )


def contract(root: Path) -> dict[str, Any]:
    """Require exact published protocol bytes, source pins and both known games."""
    for path in (CONFIG, PROTOCOL):
        if (root / path).read_bytes() != subprocess.check_output(
            ["git", "show", f"{PROTOCOL_COMMIT}:{path.as_posix()}"], cwd=root
        ):
            raise ArithmeticError("high-SPR protocol differs from publication")
    data: dict[str, Any] = json.loads((root / CONFIG).read_bytes())
    spots = data["known_phase_3_5_inputs"]
    if (
        data["schema_version"] != 1
        or data["issue"] != 4
        or data["parent_merge"] != PARENT
        or data["previously_inspected"] is not True
        or data["pr138_replay"] is not False
        or [Path(row["path"]).stem for row in spots] != list(GAMES)
        or [(row["texture"], row["position"]) for row in spots]
        != [("dry", "oop"), ("wet", "ip")]
        or any(row["pot_chips"] != 4 or row["stack_chips_each"] != 198 for row in spots)
        or data["historical_source_fingerprints"]
        != {
            "signed_control": signed_fingerprint(root),
            "dcfr_candidate": dcfr_fingerprint(root),
        }
        or data["seed_label"] != 0
        or data["stochastic_rng_used"] is not False
        or data["arms"] != [CONTROL, CANDIDATE]
        or data["work_checkpoints"] != list(LABELS)
        or data["readouts"] != ["current", "average"]
        or data["primary"]
        != "exact_restricted_nashconv_over_two_chips_divided_by_loaded_initial_pot"
        or data["default_promotion"] is not False
        or data["gates"]["accounting_absolute_tolerance"] != 1e-12
        or data["gates"]["accounting_relative_tolerance"] != 0
        or data["gates"]["saved_policy_projected_max_absolute_difference_exclusive"]
        != 1e-12
        or data["gates"]["proof_whole_cap_seconds"] != 180
        or data["gates"]["profile_whole_cap_seconds"] != 900
        or data["gates"]["own_whole_cap_seconds"] != 7200
        or data["gates"]["reference_whole_cap_seconds"] != 900
        or data["gates"]["report_whole_cap_seconds"] != 3600
        or data["gates"]["failure_save_seconds_inside_each_cap"] != 120
        or data["gates"]["worker_rss_bytes_exclusive"] != MAX_RSS
        or data["gates"]["reference_admission_seconds"] != 375.364
        or data["reference"]["comparison_only"] is not True
        or data["reference"]["version"] != "2.0.2"
    ):
        raise ArithmeticError("fixed high-SPR accounting grid changed")
    for row in spots:
        source = root / row["path"]
        if digest(source) != row["sha256"]:
            raise ArithmeticError("fixed high-SPR input changed")
        loaded: dict[str, Any] = json.loads(source.read_bytes())
        if (
            loaded["pot"] != 4
            or loaded["stacks"] != [198, 198]
            or loaded["texture"] != row["texture"]
            or loaded["actor"] != (0 if row["position"] == "oop" else 1)
        ):
            raise ArithmeticError("high-SPR public setting changed")
    for name, expected in {
        **data["pinned_sha256"],
        **data["historical_source_sha256"],
    }.items():
        if digest(root / name) != expected:
            raise ArithmeticError(f"pinned high-SPR prerequisite changed: {name}")
    return data


def spot_path(root: Path, game: str) -> Path:
    """Resolve only the two fixed, previously inspected public spot files."""
    selected: dict[str, Path] = {
        Path(row["path"]).stem: root / row["path"]
        for row in contract(root)["known_phase_3_5_inputs"]
    }
    if game not in selected:
        raise ValueError("outside fixed high-SPR input pair")
    return selected[game]


def context(root: Path, game: str) -> ScoringContext:
    """Build the identical exact-turn finite game for both historical learners."""
    source = SpotTree.build(load_spot(spot_path(root, game)))
    model = CardAbstraction.load(root / "results/card-models/potential-8.json")
    q8 = build_river_candidate(source, model)
    exact = exact_turn_candidate(source, q8)
    if recall_violations(exact):
        raise ArithmeticError("exact-turn high-SPR representation violates recall")
    masks = river_mask(exact, 0), river_mask(exact, 1)
    return ScoringContext(exact, exact, exact.exact_to_abstract, masks)
