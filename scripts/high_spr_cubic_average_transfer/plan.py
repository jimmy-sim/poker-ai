"""Bind the published cubic-average contract and fixed physical cohort."""

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

from dcfr_high_spr_80m_new_physical.plan import contract as prior_contract
from river_generalization.gate import require_archive
from river_strength.representation import build_river_candidate
from turn_exact_transfer.learning import PathSpec
from turn_exact_transfer.representation import exact_turn_candidate

from poker_ai.abstraction.model import CardAbstraction
from poker_ai.postflop.controlled_scoring import ScoringContext
from poker_ai.postflop.game import load_spot
from poker_ai.postflop.matrix import recall_violations
from poker_ai.postflop.river_distinctions import river_mask
from poker_ai.postflop.tree import SpotTree

CONFIG = Path("configs/high-spr-cubic-average-transfer.json")
PROTOCOL = Path("docs/high-spr-cubic-average-transfer.md")
PROTOCOL_COMMIT = "a570d5675b8406be5b935bf81d54c1e598d82e5c"
PARENT = "31c6438236a4241b5e9976bb969dc3490b337298"
FREEZE = Path("configs/high-spr-cubic-average-transfer-freeze.json")
SPOTS = Path("configs/high-spr-cubic-average-transfer-spots")
CONTROL = "dcfr_gamma2_control"
CANDIDATE = "dcfr_gamma3_candidate"
GAMES = ("high_dry_oop_a", "high_wet_ip_a", "high_dry_oop_b", "high_wet_ip_b")
LABELS = (40_000_000, 80_000_000)
PROFILE_WORK = 5_000_000
MAX_RSS = 1_500_000_000


def digest(path: Path) -> str:
    """Return the SHA-256 of an existing pinned input."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def contract(root: Path) -> dict[str, Any]:
    """Authenticate publication, 103 exclusions, old source and old card model."""
    for path in (CONFIG, PROTOCOL):
        if (root / path).read_bytes() != subprocess.check_output(
            ["git", "show", f"{PROTOCOL_COMMIT}:{path.as_posix()}"], cwd=root
        ):
            raise ArithmeticError("cubic-average protocol differs from publication")
    data: dict[str, Any] = json.loads((root / CONFIG).read_bytes())
    previous = prior_contract(root)
    if (
        data["schema_version"] != 1
        or data["issue"] != 4
        or data["parent_head"] != PARENT
        or data["default_promotion"] is not False
        or data["prior_exclusion_contract_sha256"]
        != digest(root / "configs/dcfr-high-spr-80m-new-physical.json")
        or data["selection"]["seed"] != 20261704
        or data["selection"]["strata"] != list(GAMES)
        or data["training"]["arms"] != [CONTROL, CANDIDATE]
        or data["training"]["gamma"] != [2, 3]
        or data["training"]["work_labels"] != list(LABELS)
        or data["training"]["rng_metadata_seed"] != 0
        or data["training"]["trainer_random_draws"] != 0
        or data["training"]["fresh_paths"] != 8
        or data["gates"]["profile_paths"] != 24
        or data["gates"]["profile_work"] != PROFILE_WORK
        or data["gates"]["per_worker_rss_bytes_strict_lt"] != MAX_RSS
        or data["gates"]["own_seconds"] != 7200
        or data["gates"]["audit_seconds"] != 900
        or data["gates"]["report_seconds"] != 3600
        or data["acceptance"]["positive_min_pairs"] != 3
        or data["acceptance"]["positive_min_each_gain_pot"] != 0.00005
        or data["acceptance"]["positive_min_each_relative_gain"] != 0.1
        or len(data["excluded_input_sha256"]) != 103
        or data["reference"]["comparison_only"] is not True
        or data["reference"]["version"] != "2.0.2"
        or any(
            data["selection"][key] != previous["selection"][key]
            for key in previous["selection"]
            if key != "seed"
        )
    ):
        raise ArithmeticError("fixed cubic-average contract changed")
    if any(
        data["excluded_input_sha256"].get(key) != value
        for key, value in previous["excluded_input_sha256"].items()
    ):
        raise ArithmeticError("prior physical exclusions changed")
    for name, expected in {
        **data["excluded_input_sha256"],
        **data["historical_source_sha256"],
        "uv.lock": data["uv_lock_sha256"],
    }.items():
        path = root / name
        if path.is_symlink() or digest(path) != expected:
            raise ArithmeticError("pinned cubic-average prerequisite changed: " + name)
    # The authenticated old contract pins the same public templates, card model,
    # library source and selection math. Reuse those values without modifying it.
    data["templates"] = previous["templates"]
    return data


def paths() -> tuple[PathSpec, ...]:
    """Control then candidate for every frozen stratum."""
    return tuple(
        PathSpec(index, game, arm)
        for index, (game, arm) in enumerate(
            (game, arm) for game in GAMES for arm in (CONTROL, CANDIDATE)
        )
    )


def frozen_spots(root: Path) -> dict[str, Path]:
    """Resolve only the committed, authenticated score-free cohort."""
    from high_spr_cubic_average_transfer.gate import SELECTION, source_fingerprint

    data = contract(root)
    path = root / FREEZE
    if (
        path.is_symlink()
        or not path.is_file()
        or path.read_bytes()
        != subprocess.check_output(
            ["git", "show", f"HEAD:{FREEZE.as_posix()}"], cwd=root
        )
    ):
        raise ArithmeticError("cubic-average freeze absent or differs from commit")
    stored: dict[str, Any] = json.loads(path.read_bytes())
    fingerprint = source_fingerprint(root)
    if (
        stored["status"] != "selected"
        or stored["selection_seed"] != data["selection"]["seed"]
        or stored["source_fingerprint"] != fingerprint
        or [row["name"] for row in stored["spots"]] != list(GAMES)
    ):
        raise ArithmeticError("fixed cubic-average cohort changed")
    selected: dict[str, Path] = {}
    for row in stored["spots"]:
        spot = root / SPOTS / f"{row['name']}.json"
        if (
            row["path"] != spot.relative_to(root).as_posix()
            or spot.is_symlink()
            or digest(spot) != row["sha256"]
        ):
            raise ArithmeticError("frozen cubic-average physical input changed")
        selected[row["name"]] = spot
    require_archive(root, root / SELECTION, "selected", fingerprint)
    return selected


def context(root: Path, game: str) -> ScoringContext:
    """Construct the same exact finite game for both learning arms."""
    source = SpotTree.build(load_spot(spot_path(root, game)))
    model = CardAbstraction.load(root / "results/card-models/potential-8.json")
    q8 = build_river_candidate(source, model)
    exact = exact_turn_candidate(source, q8)
    if recall_violations(exact):
        raise ArithmeticError("exact-turn cubic-average game violates recall")
    return ScoringContext(
        exact,
        exact,
        exact.exact_to_abstract,
        (river_mask(exact, 0), river_mask(exact, 1)),
    )


def spot_path(root: Path, game: str) -> Path:
    """Resolve only one of the four authenticated physical inputs."""
    spots = frozen_spots(root)
    if game not in spots:
        raise ValueError("outside fixed cubic-average cohort")
    return spots[game]
