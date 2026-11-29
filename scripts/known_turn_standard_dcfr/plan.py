"""Bind the published four-game standard-DCFR transfer grid."""

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

from known_turn_collision_medium_transfer.plan import (
    CANDIDATE as PRIOR_ARM,
)
from known_turn_collision_medium_transfer.plan import (
    GAMES as PRIOR_GAMES,
)
from known_turn_collision_medium_transfer.plan import (
    context as prior_context,
)
from turn_exact_transfer.learning import PathSpec

from poker_ai.postflop.controlled_scoring import ScoringContext

CONFIG = Path("configs/known-turn-standard-dcfr.json")
PROTOCOL = Path("docs/known-turn-standard-dcfr.md")
CONFIG_SHA256 = "b360415a554736832826dd6aced8c28215f5ac1d01b29098b1c97017ba4d2af9"
PROTOCOL_SHA256 = "adfc43e6f60ffbbb2f8efccadc498ce1907a6317b056985273de53c29757d52f"
PROTOCOL_COMMIT = "0872ee4bd9824508d116a0e08df937679d10799f"
ARM = "standard_dcfr_1p5_0_2_exact_turn_river"
GAMES: tuple[str, ...] = PRIOR_GAMES
LABELS = (10_000_000, 20_000_000, 40_000_000)
READOUTS = ("current", "average")
PROFILE_WORK = 5_000_000
MAX_RSS = 1_500_000_000
EXPECTED_WORK = (10_117_956, 20_235_912, 40_205_562)


def digest(path: Path) -> str:
    """SHA-256 of an exact published or archived input."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def paths() -> tuple[PathSpec, ...]:
    """One deterministic candidate per already inspected game, fixed order."""
    return tuple(PathSpec(index, game, ARM) for index, game in enumerate(GAMES))


def contract(root: Path) -> dict[str, Any]:
    """Require exact prospective bytes and every immutable prerequisite."""
    if (
        digest(root / CONFIG) != CONFIG_SHA256
        or digest(root / PROTOCOL) != PROTOCOL_SHA256
    ):
        raise ArithmeticError("published standard-DCFR protocol changed")
    for path in (CONFIG, PROTOCOL):
        if (root / path).read_bytes() != subprocess.check_output(
            ["git", "show", f"{PROTOCOL_COMMIT}:{path.as_posix()}"], cwd=root
        ):
            raise ArithmeticError("standard-DCFR contract differs from Git publication")
    data: dict[str, Any] = json.loads((root / CONFIG).read_bytes())
    if (
        data["issue"] != 4
        or data["parent_merge"] != "6f00940e45a8dc14779ae4343be184fd92aab09b"
        or [row["name"] for row in data["selection"]["games"]] != list(GAMES)
        or data["selection"]["previously_inspected"] is not True
        or data["selection"]["requires_turn_collisions"] is not True
        or data["candidate"]["parameters"] != {"alpha": 1.5, "beta": 0, "gamma": 2}
        or data["candidate"]["arm"] != ARM
        or data["control"]["rules"]
        != {
            "regret_rule": "signed",
            "regret_weight": "linear",
            "average_weight": "linear",
        }
        or data["training"]["matched_work_labels"] != list(LABELS)
        or data["training"]["readouts"] != list(READOUTS)
        or tuple(
            data["training"]["expected_actual_work_by_label"][str(label)]
            for label in LABELS
        )
        != EXPECTED_WORK
        or data["training"]["candidate_policy_cases"] != 24
        or data["training"]["control_policy_cases_reused"] != 24
        or data["training"]["stochastic_rng_used"] is not False
        or data["compute"]["profile_paths"] != 12
        or data["compute"]["profile_work_label"] != PROFILE_WORK
        or data["compute"]["profile_repeats_per_candidate_path"] != 3
        or data["compute"]["workers"] != 2
        or data["compute"]["max_worker_peak_rss_bytes_exclusive"] != MAX_RSS
        or data["compute"]["caps_seconds"]
        != {
            "proof_whole": 180,
            "profile_whole": 900,
            "own_whole": 7200,
            "native_audit_whole": 900,
        }
        or data["native"]["candidate_cases"] != 24
        or data["native"]["tolerance_chips"] != 1e-9
        or data["default_promotion"] is not False
    ):
        raise ArithmeticError("fixed standard-DCFR grid changed")
    for name, expected in data["pinned_inputs_sha256"].items():
        if digest(root / name) != expected:
            raise ArithmeticError(f"standard-DCFR prerequisite changed: {name}")
    for row in data["selection"]["games"]:
        if digest(root / row["path"]) != row["sha256"]:
            raise ArithmeticError("frozen known spot changed")
    return data


def context(root: Path, game: str) -> ScoringContext:
    """Reuse exact-turn representation on a fixed known game."""
    contract(root)
    if game not in GAMES:
        raise ValueError("outside fixed four-game grid")
    return prior_context(root, game, PRIOR_ARM)
