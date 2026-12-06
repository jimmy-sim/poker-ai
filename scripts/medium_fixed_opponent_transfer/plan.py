"""Bind the published issue #170 protocol without changing historical learners."""

from __future__ import annotations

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

PROTOCOL = Path("docs/medium-fixed-opponent-transfer.md")
EXCLUSIONS = Path("configs/medium-fixed-opponent-exclusions.json")
PROTOCOL_COMMIT = "63a28281dbf8eaa5a11503f9258faa3f4d1de415"
PROTOCOL_SHA256 = "b3c5a9aff672d8367d8f6646b9c344b90e56140ca268014812c832e793a38e5a"
EXCLUSIONS_SHA256 = "0f8fc0d92761fb808d06009dbd98ceb7390a53eac0dd31d2c4afa64ca635d752"
BASE = "a5ec22ff6d1458ce642058649275b2865436bc4d"
OUTPUT = Path("results/medium-fixed-opponent-transfer")
FREEZE = Path("configs/medium-fixed-opponent-transfer-freeze.json")
SPOT_FOLDER = Path("configs/medium-fixed-opponent-transfer-spots")
GAMES = ("medium_dry_oop_a", "medium_wet_oop_a", "medium_dry_oop_b", "medium_wet_oop_b")
CONTROL = "signed_full_exact_turn_river"
CANDIDATE = "standard_dcfr_1p5_0_2_exact_turn_river"
LABELS = (40_000_000, 80_000_000)
PROFILE_WORK = 5_000_000
SELECTION_SEED = 20261705
MAX_RSS = 1_500_000_000
TEMPLATES = {
    "dry": (
        Path(
            "configs/known-turn-collision-medium-transfer-spots/collision_medium_dry_oop_a.json"
        ),
        "ef6d85948f38e73cc6203f49cfcbd311c4d5f6b96e76a11ae95704b653c801e5",
    ),
    "wet": (
        Path(
            "configs/known-turn-collision-medium-transfer-spots/collision_medium_wet_oop_a.json"
        ),
        "b220c7c91ddfbefa8333b6ca27db81c94151421f966042f06c81d1b3ae6ac7ad",
    ),
}
HISTORICAL_SHA256 = {
    "scripts/known_turn_standard_dcfr/capture.py": (
        "571e3874405a9fbac12bf022795922a56f2aa39f2a47f49f1601252000c06d0a"
    ),
    "scripts/known_turn_standard_dcfr/learning_kernel.py": (
        "04bcf6b8de7f4bb21ef527c50ca7810f1617516e94e4bf628493250af7e65cf2"
    ),
    "uv.lock": "db5529861ae56225daaf8a18513013e52bee88ef667227855b719a7e1364250c",
}
SIGNED_FINGERPRINT = "4ab36412d18231aada57b9cc4a4e96c9491f3e37418f8794e7768d3d19073eb0"
DCFR_FINGERPRINT = "65e92eb5ee697e9391952b5b34a7fd4d612d2dc88000bde06f0b598ece732feb"


def digest(path: Path) -> str:
    """Hash exact archived bytes."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def contract(root: Path) -> dict[str, Any]:
    """Reject changed prospective or historical source/input identities."""
    if (
        digest(root / PROTOCOL) != PROTOCOL_SHA256
        or digest(root / EXCLUSIONS) != EXCLUSIONS_SHA256
    ):
        raise ArithmeticError("published issue170 protocol or exclusions changed")
    for path in (PROTOCOL, EXCLUSIONS):
        if (root / path).read_bytes() != subprocess.check_output(
            ["git", "show", f"{PROTOCOL_COMMIT}:{path.as_posix()}"], cwd=root
        ):
            raise ArithmeticError("issue170 protocol differs from published commit")
    if subprocess.run(
        ["git", "merge-base", "--is-ancestor", BASE, "HEAD"],
        cwd=root,
        check=False,
    ).returncode:
        raise ArithmeticError("issue170 base merge absent")
    for name, expected in HISTORICAL_SHA256.items():
        if digest(root / name) != expected:
            raise ArithmeticError(f"historical source or lock changed: {name}")
    for name, (path, expected) in TEMPLATES.items():
        if digest(root / path) != expected:
            raise ArithmeticError(f"{name} public template changed")
    inventory: dict[str, Any] = json.loads((root / EXCLUSIONS).read_bytes())
    if (
        inventory["schema"] != "medium-fixed-opponent-exclusions-v1"
        or inventory["base_commit"] != BASE
        or len(inventory["entries"]) != 103
    ):
        raise ArithmeticError("fixed 103-input inventory changed")
    for name, row in inventory["entries"].items():
        path = root / name
        if path.is_symlink() or digest(path) != row["sha256"]:
            raise ArithmeticError(f"prior input bytes changed: {name}")
        original = json.loads(path.read_bytes())
        if original["board"] != row["board"] or len(row["board"]) != 4:
            raise ArithmeticError(f"prior input board changed: {name}")
    if (
        signed_fingerprint(root) != SIGNED_FINGERPRINT
        or dcfr_fingerprint(root) != DCFR_FINGERPRINT
    ):
        raise ArithmeticError("historical learner source fingerprint changed")
    return inventory


def paths() -> tuple[PathSpec, ...]:
    """Control then candidate on four frozen strata, fixed order."""
    return tuple(
        PathSpec(index, game, arm)
        for index, (game, arm) in enumerate(
            (game, arm) for game in GAMES for arm in (CONTROL, CANDIDATE)
        )
    )


def frozen_spots(root: Path) -> dict[str, Path]:
    """Resolve only the committed, score-free first-eligible four-spot cohort."""
    from medium_fixed_opponent_transfer.gate import (
        require_selection,
        source_fingerprint,
    )

    freeze = root / FREEZE
    if not freeze.is_file() or freeze.is_symlink():
        raise FileNotFoundError("published physical-input freeze missing")
    if freeze.read_bytes() != subprocess.check_output(
        ["git", "show", f"HEAD:{FREEZE.as_posix()}"], cwd=root
    ):
        raise ArithmeticError("physical-input freeze differs from committed bytes")
    record: dict[str, Any] = json.loads(freeze.read_bytes())
    if (
        record["status"] != "selected"
        or record["selection_seed"] != SELECTION_SEED
        or record["source_fingerprint"] != source_fingerprint(root)
        or [row["name"] for row in record["spots"]] != list(GAMES)
    ):
        raise ArithmeticError("fixed four-spot freeze changed")
    spots: dict[str, Path] = {}
    for row in record["spots"]:
        path = root / SPOT_FOLDER / f"{row['name']}.json"
        if (
            row["path"] != path.relative_to(root).as_posix()
            or not path.is_file()
            or path.is_symlink()
            or digest(path) != row["sha256"]
        ):
            raise ArithmeticError("frozen physical input changed")
        spots[row["name"]] = path
    require_selection(root, record["source_fingerprint"])
    return spots


def context(root: Path, game: str) -> ScoringContext:
    """Build the same exact-turn game and action arrays for both arms."""
    spots = frozen_spots(root)
    if game not in spots:
        raise ValueError("outside frozen four-game cohort")
    source = SpotTree.build(load_spot(spots[game]))
    model = CardAbstraction.load(root / "results/card-models/potential-8.json")
    q8 = build_river_candidate(source, model)
    exact = exact_turn_candidate(source, q8)
    if (
        exact.source is not source
        or recall_violations(exact)
        or len(exact.player) > 200_000
        or not len(exact.keys)
    ):
        raise ArithmeticError("frozen exact-turn representation invalid")
    masks = river_mask(exact, 0), river_mask(exact, 1)
    return ScoringContext(exact, exact, exact.exact_to_abstract, masks)
