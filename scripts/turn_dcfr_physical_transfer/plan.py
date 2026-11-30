"""Bind the published score-free selection and matched-work transfer grid."""

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

from river_generalization.selection import rank_signature
from river_strength.representation import build_river_candidate
from turn_exact_transfer.learning import PathSpec
from turn_exact_transfer.representation import exact_turn_candidate

from poker_ai.abstraction.model import CardAbstraction
from poker_ai.cards import parse_card
from poker_ai.postflop.controlled_scoring import ScoringContext
from poker_ai.postflop.game import load_spot
from poker_ai.postflop.matrix import recall_violations
from poker_ai.postflop.river_distinctions import river_mask
from poker_ai.postflop.tree import SpotTree

CONFIG = Path("configs/turn-dcfr-physical-transfer.json")
PROTOCOL = Path("docs/turn-dcfr-physical-transfer.md")
CONFIG_SHA256 = "02c6e7b5b0a50697f6c90aaa90fe09672884568c054e1a608e5674101f306499"
PROTOCOL_SHA256 = "8d913436c4139115df0710d5411095acdee9f53934b2ff33693da68174800204"
PROTOCOL_COMMIT = "f9d42e513db9d8d05ba7300fe8a03e725faa4ff1"
PARENT = "56f102f5b7eb7e17c3cfedf931f2f8ce91affc7c"
CONTROL = "signed_full_exact_turn_river"
CANDIDATE = "standard_dcfr_1p5_0_2_exact_turn_river"
GAMES = ("medium_dry_oop_a", "medium_wet_oop_a", "medium_dry_oop_b", "medium_wet_oop_b")
LABELS = (10_000_000, 20_000_000, 40_000_000)
PROFILE_WORK = 5_000_000
MAX_RSS = 1_500_000_000
SPOTS = Path("configs/turn-dcfr-physical-transfer-spots")


def digest(path: Path) -> str:
    """SHA-256 of a published input or raw selection record."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def paths() -> tuple[PathSpec, ...]:
    """Pair control then candidate per game; parity fixes worker assignment."""
    return tuple(
        PathSpec(index, game, arm)
        for index, (game, arm) in enumerate(
            (game, arm) for game in GAMES for arm in (CONTROL, CANDIDATE)
        )
    )


def contract(root: Path) -> dict[str, Any]:
    """Check immutable protocol and complete prior-input inventory before use."""
    if (
        digest(root / CONFIG) != CONFIG_SHA256
        or digest(root / PROTOCOL) != PROTOCOL_SHA256
    ):
        raise ArithmeticError("published physical-transfer protocol changed")
    for path in (CONFIG, PROTOCOL):
        if (root / path).read_bytes() != subprocess.check_output(
            ["git", "show", f"{PROTOCOL_COMMIT}:{path.as_posix()}"], cwd=root
        ):
            raise ArithmeticError(
                "physical-transfer protocol differs from Git publication"
            )
    data: dict[str, Any] = json.loads((root / CONFIG).read_bytes())
    select = data["selection"]
    compute = data["compute"]
    if (
        data["schema_version"] != 1
        or data["issue"] != 4
        or data["parent_merge"] != PARENT
        or data["control"]["arm"] != CONTROL
        or data["candidate"]["arm"] != CANDIDATE
        or data["candidate"]["learner"]
        != (
            "frozen PR129 full DCFR(1.5,0,2), including update order, "
            "unweighted regret increments, positive/negative decay and "
            "quadratic average recency"
        )
        or data["training"]["matched_charged_work_labels"] != list(LABELS)
        or data["training"]["seed_consumed"] is not False
        or data["training"]["seed_label"] != 0
        or data["training"]["workers"] != 2
        or data["training"]["paths_per_arm"] != 4
        or select["seed"] != 20261630
        or select["strata"] != list(GAMES)
        or select["max_candidates_per_stratum"] != 20
        or select["max_board_draws_per_candidate"] != 10_000
        or select["max_tree_nodes"] != 200_000
        or select["private_combos_per_seat"] != 5
        or select["range_weight_values"] != [1, 2, 3]
        or select["minimum_turn_collisions"] != 0
        or select["screen_may_read_policies_or_scores"] is not False
        or select["whole_cap_seconds"] != 900
        or select["failure_save_reserve_within_cap_seconds"] != 120
        or compute["caps_seconds"]
        != {
            "selection_whole": 900,
            "proof_whole": 180,
            "profile_whole": 900,
            "own_whole": 7200,
            "native_audit_whole": 900,
        }
        or compute["profile_paths"] != 24
        or compute["profile_repeats_per_path"] != 3
        or compute["profile_work_label"] != PROFILE_WORK
        or compute["max_worker_peak_rss_bytes_exclusive"] != MAX_RSS
        or data["native"]["version"] != "OpenSpiel 2.0.2"
        or data["native"]["tolerance_chips"] != 1e-9
        or data["native"]["comparison_only"] is not True
        or data["default_promotion"] is not False
    ):
        raise ArithmeticError("fixed physical-transfer grid changed")
    old: dict[str, str] = data["all_prior_inspected_inputs_sha256"]
    if (
        len(old) != 83
        or sum(
            name.startswith(
                "results/known-turn-collision-medium-transfer/screen/attempts/"
            )
            for name in old
        )
        != 34
    ):
        raise ArithmeticError("complete 83-input exclusion inventory missing")
    for name, expected in {**old, **data["pinned_inputs_sha256"]}.items():
        if digest(root / name) != expected:
            raise ArithmeticError("pinned physical-transfer input changed: " + name)
    return data


def forbidden_signatures(
    root: Path, data: dict[str, Any]
) -> set[tuple[tuple[int, ...], int]]:
    """Exclude all inspected rank structures regardless of physical suits."""
    return {
        rank_signature(
            [
                parse_card(card)
                for card in json.loads((root / name).read_bytes())["board"]
            ]
        )
        for name in data["all_prior_inspected_inputs_sha256"]
    }


def context(root: Path, game: str, arm: str) -> ScoringContext:
    """Construct the same exact-turn finite game for both learner arms."""
    contract(root)
    if game not in GAMES or arm not in (CONTROL, CANDIDATE):
        raise ValueError("outside fixed physical-transfer grid")
    source = SpotTree.build(load_spot(root / SPOTS / f"{game}.json"))
    model = CardAbstraction.load(root / "results/card-models/potential-8.json")
    q8 = build_river_candidate(source, model)
    exact = exact_turn_candidate(source, q8)
    if recall_violations(exact):
        raise ArithmeticError("exact-turn representation violates recall")
    masks = river_mask(exact, 0), river_mask(exact, 1)
    return ScoringContext(exact, exact, exact.exact_to_abstract, masks)
