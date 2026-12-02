"""Bind the published four-input high-SPR physical-transfer contract."""

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

from dcfr_high_spr_accounting.gate import source_fingerprint as pr140_fingerprint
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

CONFIG = Path("configs/dcfr-high-spr-80m-new-physical.json")
PROTOCOL = Path("docs/dcfr-high-spr-80m-new-physical.md")
PROTOCOL_COMMIT = "9ec536862ede95edb629148a4fb891d85b877d9f"
PARENT = "0ce12b7ca0682bcdd81b353b820a8b8af6fdaf38"
FREEZE = Path("configs/dcfr-high-spr-80m-new-physical-freeze.json")
SPOTS = Path("configs/dcfr-high-spr-80m-new-physical-spots")
CONTROL = "historical_signed_linear_control"
CANDIDATE = "historical_dcfr_isolated_accounting_candidate"
GAMES = ("high_dry_oop_a", "high_wet_ip_a", "high_dry_oop_b", "high_wet_ip_b")
LABELS = (40_000_000, 80_000_000)
PROFILE_WORK = 5_000_000
MAX_RSS = 1_500_000_000


def digest(path: Path) -> str:
    """SHA-256 of one pinned prerequisite or retained physical input."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def paths() -> tuple[PathSpec, ...]:
    """Control then candidate for each of four fixed strata."""
    return tuple(
        PathSpec(index, game, arm)
        for index, (game, arm) in enumerate(
            (game, arm) for game in GAMES for arm in (CONTROL, CANDIDATE)
        )
    )


def contract(root: Path) -> dict[str, Any]:
    """Require the published plan, 99 exclusions and historical source pins."""
    for path in (CONFIG, PROTOCOL):
        if (root / path).read_bytes() != subprocess.check_output(
            ["git", "show", f"{PROTOCOL_COMMIT}:{path.as_posix()}"], cwd=root
        ):
            raise ArithmeticError("physical-transfer protocol differs from publication")
    data: dict[str, Any] = json.loads((root / CONFIG).read_bytes())
    select = data["selection"]
    gates = data["gates"]
    training = data["training"]
    if (
        data["schema_version"] != 1
        or data["issue"] != 4
        or data["parent_merge"] != PARENT
        or data["prior_pr140_replay"] is not False
        or data["prior_pr141_or_pr142_replay"] is not False
        or data["default_promotion"] is not False
        or data["scope"]
        != (
            "new_score_free_physical_inputs_on_two_known_high_spr_templates_"
            "not_unseen_template_or_full_game"
        )
        or len(data["excluded_input_sha256"]) != 99
        or select["seed"] != 20261703
        or select["strata"] != list(GAMES)
        or select["board_draws_per_stratum_max"] != 10_000
        or select["candidate_spots_per_stratum"] != 1
        or select["private_combos_per_seat"] != 2
        or select["range_weight_integers_inclusive"] != [1, 3]
        or select["max_tree_nodes"] != 200_000
        or select["whole_cap_seconds"] != 900
        or select["failure_save_seconds_inside_cap"] != 120
        or select["no_policy_score_or_reference_selection"] is not True
        or select["no_replacement_after_structural_failure"] is not True
        or training["arms"] != [CONTROL, CANDIDATE]
        or training["work_checkpoints"] != list(LABELS)
        or training["readouts"] != ["current", "average"]
        or training["seed_label"] != 0
        or training["stochastic_rng_used"] is not False
        or training["fresh_initialization"] is not True
        or training["matched_actual_work"] is not True
        or data["primary"]
        != "exact_restricted_nashconv_over_two_chips_divided_by_loaded_initial_pot"
        or gates["accounting_absolute_tolerance"] != 1e-12
        or gates["accounting_relative_tolerance"] != 0
        or gates["saved_policy_projected_max_absolute_difference_exclusive"] != 1e-12
        or gates["scalar_reconciliation_absolute_tolerance_chips"] != 1e-9
        or gates["audit_max_absolute_error_chips_exclusive"] != 1e-9
        or gates["worker_rss_bytes_exclusive"] != MAX_RSS
        or gates["profile_paths"] != 24
        or gates["profile_work_each"] != PROFILE_WORK
        or gates["selection_whole_cap_seconds"] != 900
        or gates["proof_whole_cap_seconds"] != 180
        or gates["profile_whole_cap_seconds"] != 900
        or gates["own_whole_cap_seconds"] != 7200
        or gates["reference_whole_cap_seconds"] != 900
        or gates["report_whole_cap_seconds"] != 3600
        or gates["failure_save_seconds_inside_each_cap"] != 120
        or gates["own_admission_t_formula"] != "2*(T+600)<7200"
        or gates["reference_admission_seconds"] != 630.726
        or data["reference"]["version"] != "2.0.2"
        or data["reference"]["comparison_only"] is not True
        or data["historical_source_fingerprints"]
        != {
            "signed_control": signed_fingerprint(root),
            "dcfr_candidate": dcfr_fingerprint(root),
        }
        or data["pr140_isolated_source_fingerprint"] != pr140_fingerprint(root)
    ):
        raise ArithmeticError("fixed high-SPR physical-transfer contract changed")
    for name, expected in {
        **data["pinned_sha256"],
        **data["historical_source_sha256"],
        **data["excluded_input_sha256"],
    }.items():
        if digest(root / name) != expected:
            raise ArithmeticError("pinned physical-transfer byte changed: " + name)
    templates = data["templates"]
    if [(row["texture"], row["position"], row["path"]) for row in templates] != [
        ("dry", "oop", "configs/spots/dry_high_oop.json"),
        ("wet", "ip", "configs/spots/wet_high_ip.json"),
    ] or any(
        digest(root / row["path"]) != row["sha256"]
        or row["pot_chips"] != 4
        or row["stack_chips_each"] != 198
        for row in templates
    ):
        raise ArithmeticError("fixed high-SPR public templates changed")
    return data


def frozen_spots(root: Path) -> dict[str, Path]:
    """Load only the published four-input cohort after score-free selection."""
    from dcfr_high_spr_80m_new_physical.gate import (
        require_archive,
        source_fingerprint,
    )

    data = contract(root)
    freeze = root / FREEZE
    if not freeze.is_file() or freeze.is_symlink():
        raise FileNotFoundError("published high-SPR physical freeze missing")
    if freeze.read_bytes() != subprocess.check_output(
        ["git", "show", f"HEAD:{FREEZE.as_posix()}"], cwd=root
    ):
        raise ArithmeticError("physical-input freeze differs from committed bytes")
    stored: dict[str, Any] = json.loads(freeze.read_bytes())
    if (
        stored["status"] != "selected"
        or stored["selection_seed"] != data["selection"]["seed"]
        or [row["name"] for row in stored["spots"]] != list(GAMES)
        or stored["source_fingerprint"] != source_fingerprint(root)
    ):
        raise ArithmeticError("four-input physical freeze changed")
    selected: dict[str, Path] = {}
    for row in stored["spots"]:
        path = root / SPOTS / f"{row['name']}.json"
        if (
            row["path"] != path.relative_to(root).as_posix()
            or path.is_symlink()
            or not path.is_file()
            or digest(path) != row["sha256"]
        ):
            raise ArithmeticError("frozen high-SPR physical spot changed")
        selected[row["name"]] = path
    require_archive(
        root,
        root / "results/dcfr-high-spr-80m-new-physical/selection",
        "selected",
        stored["source_fingerprint"],
    )
    return selected


def spot_path(root: Path, game: str) -> Path:
    """Resolve only one of the four published high-SPR physical inputs."""
    selected = frozen_spots(root)
    if game not in selected:
        raise ValueError("outside fixed physical-input cohort")
    return selected[game]


def context(root: Path, game: str) -> ScoringContext:
    """Build the same exact-turn finite game for both unchanged learners."""
    source = SpotTree.build(load_spot(spot_path(root, game)))
    model = CardAbstraction.load(root / "results/card-models/potential-8.json")
    q8 = build_river_candidate(source, model)
    exact = exact_turn_candidate(source, q8)
    if recall_violations(exact):
        raise ArithmeticError("exact-turn physical representation violates recall")
    masks = river_mask(exact, 0), river_mask(exact, 1)
    return ScoringContext(exact, exact, exact.exact_to_abstract, masks)
