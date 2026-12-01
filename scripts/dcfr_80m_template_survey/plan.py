"""Bind the published four-input, matched 80m known-template survey."""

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

CONFIG = Path("configs/dcfr-80m-known-template-survey.json")
PROTOCOL = Path("docs/dcfr-80m-known-template-survey.md")
PROTOCOL_COMMIT = "0e17c72425feffcfa757d2e2bc330f64245b8baa"
PARENT = "97116bb3ee3bb7b9eff3ccda68b422a29ff6f8a2"
CONTROL = "signed_full_exact_turn_river"
CANDIDATE = "standard_dcfr_1p5_0_2_exact_turn_river"
GAMES = (
    "fresh_low_dry_oop",
    "fresh_low_wet_ip",
    "fresh_medium_dry_ip",
    "fresh_medium_wet_oop",
)
LABELS = (40_000_000, 80_000_000)
PROFILE_WORK = 5_000_000
MAX_RSS = 1_500_000_000


def digest(path: Path) -> str:
    """Hash a pinned published byte input."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def paths() -> tuple[PathSpec, ...]:
    """Pair control then candidate in the frozen four-game order."""
    return tuple(
        PathSpec(index, game, arm)
        for index, (game, arm) in enumerate(
            (game, arm) for game in GAMES for arm in (CONTROL, CANDIDATE)
        )
    )


def contract(root: Path) -> dict[str, Any]:
    """Require published exact protocol bytes and every fixed input."""
    for path in (CONFIG, PROTOCOL):
        if (root / path).read_bytes() != subprocess.check_output(
            ["git", "show", f"{PROTOCOL_COMMIT}:{path.as_posix()}"], cwd=root
        ):
            raise ArithmeticError(
                "known-template survey protocol differs from publication"
            )
    data: dict[str, Any] = json.loads((root / CONFIG).read_bytes())
    if (
        data["schema_version"] != 1
        or data["issue"] != 4
        or data["parent_merge"] != PARENT
        or [row["name"] for row in data["selection"]["spots"]] != list(GAMES)
        or data["selection"]["previously_inspected"] is not True
        or data["selection"]["rule"]
        != "all four fixed pre-existing files in listed order; no draw or substitution"
        or data["historical_source_fingerprints"]
        != {
            "signed_control": signed_fingerprint(root),
            "dcfr_candidate": dcfr_fingerprint(root),
        }
        or data["control"]["arm"] != CONTROL
        or data["candidate"]["arm"] != CANDIDATE
        or data["candidate"]["parameters"] != {"alpha": 1.5, "beta": 0, "gamma": 2}
        or data["training"]["matched_charged_work_labels"] != list(LABELS)
        or data["training"]["seed_label"] != 0
        or data["training"]["stochastic_rng_used"] is not False
        or data["training"]["paths"] != 8
        or data["training"]["workers"] != 2
        or data["training"]["paths_per_arm"] != 4
        or data["compute"]["profile_paths"] != 24
        or data["compute"]["profile_repeats_per_path"] != 3
        or data["compute"]["profile_work_label"] != PROFILE_WORK
        or data["compute"]["max_worker_peak_rss_bytes_exclusive"] != MAX_RSS
        or data["compute"]["caps_seconds"]
        != {
            "proof_whole": 180,
            "profile_whole": 900,
            "own_whole": 7200,
            "native_audit_whole": 900,
            "report_whole": 3600,
        }
        or data["native"]["cases"] != 32
        or data["native"]["version"] != "OpenSpiel 2.0.2"
        or data["native"]["comparison_only"] is not True
        or data["default_promotion"] is not False
    ):
        raise ArithmeticError("fixed known-template survey grid changed")
    for row in data["selection"]["spots"]:
        if digest(root / row["path"]) != row["sha256"]:
            raise ArithmeticError("fixed known-template spot changed")
    for name, expected in data["pinned_inputs_sha256"].items():
        if digest(root / name) != expected:
            raise ArithmeticError(f"pinned survey prerequisite changed: {name}")
    return data


def context(root: Path, game: str) -> ScoringContext:
    """Build the same exact-turn finite game for both learner arms."""
    source = SpotTree.build(load_spot(spot_path(root, game)))
    model = CardAbstraction.load(root / "results/card-models/potential-8.json")
    q8 = build_river_candidate(source, model)
    exact = exact_turn_candidate(source, q8)
    if recall_violations(exact):
        raise ArithmeticError("exact-turn representation violates recall")
    masks = river_mask(exact, 0), river_mask(exact, 1)
    return ScoringContext(exact, exact, exact.exact_to_abstract, masks)


def spot_path(root: Path, game: str) -> Path:
    """Return one of the four verified public spot paths."""
    data = contract(root)
    selected = {row["name"]: row["path"] for row in data["selection"]["spots"]}
    if game not in selected:
        raise ValueError("outside fixed known-template grid")
    return root / str(selected[game])
