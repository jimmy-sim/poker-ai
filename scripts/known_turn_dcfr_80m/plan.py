"""Immutable published contract for one known-game 80m budget comparison."""

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

from known_turn_standard_dcfr.plan import GAMES as PRIOR_GAMES
from turn_exact_transfer.learning import PathSpec

CONFIG = Path("configs/known-turn-dcfr-80m.json")
GAMES: tuple[str, ...] = PRIOR_GAMES
PROTOCOL = Path("docs/known-turn-dcfr-80m.md")
PROTOCOL_COMMIT = "7422c1593516aa026a49cddf199f4c154cd0121b"
CONFIG_SHA256 = "f2bec5209333985cff7f9abb65736d2ec4b68d3c3557d7534751bb49e4a8cbcc"
PROTOCOL_SHA256 = "b83afc943ac18465a63348dc0edbb8dac8040969b1529baf714e3861e5642dd0"
CONTROL = "signed_full_exact_turn_river"
CANDIDATE = "standard_dcfr_1p5_0_2_exact_turn_river"
LABELS = (40_000_000, 80_000_000)
ACTUAL_WORK = (40_205_562, 80_144_862)
PROFILE_WORK = 5_000_000
MAX_RSS = 1_500_000_000


def digest(path: Path) -> str:
    """SHA-256 of a pinned local byte stream."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def paths() -> tuple[PathSpec, ...]:
    """Fixed dry/wet cohort, control then candidate within each game."""
    ordered = tuple(
        (game, arm)
        for dry, wet in ((GAMES[0], GAMES[1]), (GAMES[2], GAMES[3]))
        for arm in (CONTROL, CANDIDATE)
        for game in (dry, wet)
    )
    return tuple(
        PathSpec(index, game, arm) for index, (game, arm) in enumerate(ordered)
    )


def contract(root: Path) -> dict[str, Any]:
    """Reject changes to the prospective rule or historical evidence pins."""
    if (
        digest(root / CONFIG) != CONFIG_SHA256
        or digest(root / PROTOCOL) != PROTOCOL_SHA256
    ):
        raise ArithmeticError("published 80m protocol bytes changed")
    for path in (CONFIG, PROTOCOL):
        if (root / path).read_bytes() != subprocess.check_output(
            ["git", "show", f"{PROTOCOL_COMMIT}:{path.as_posix()}"], cwd=root
        ):
            raise ArithmeticError("80m protocol differs from published commit")
    data: dict[str, Any] = json.loads((root / CONFIG).read_bytes())
    training = data["training"]
    compute = data["compute"]
    accept = data["acceptance"]
    if (
        data["schema_version"] != 1
        or data["issue"] != 4
        or data["parent_merge"] != "15040198ef5301899c4664484c818f94cc2f5db8"
        or [row["name"] for row in data["selection"]["games"]] != list(GAMES)
        or any(
            row["previously_inspected"] is not True
            for row in data["selection"]["games"]
        )
        or training["arms"] != [CONTROL, CANDIDATE]
        or training["paths"] != 8
        or training["seed_metadata"] != 0
        or training["stochastic_rng_used"] is not False
        or training["target_order"] != [0, 1]
        or training["fresh_uniform_t1"] is not True
        or training["warm_start"] is not False
        or training["work_labels"] != list(LABELS)
        or training["actual_work"] != list(ACTUAL_WORK)
        or training["readouts"] != ["current", "average"]
        or training["initial_pot_chips"] != 36
        or training["replay_probability_tolerance"] != 1e-9
        or training["replay_scalar_tolerance_chips"] != 1e-9
        or data["metrics"]["all_scalar_cases"] != 32
        or data["metrics"]["row_tolerance_chips"] != 1e-9
        or data["metrics"]["nonnegative_slack_chips"] != 1e-12
        or accept["absolute_fraction_initial_pot_max"] != 0.01
        or accept["worst_fraction_initial_pot_max"] != 0.025
        or accept["whole_coverage_min"] != 0.95
        or accept["recall_violations_max"] != 0
        or accept["minimum_improved_pairs_each_axis"] != 3
        or accept["paired_delta_improvement_fraction_max"] != -0.001
        or accept["fourth_pair_regression_fraction_max"] != 0.001
        or accept["turn_improvement_chips_min"] != 0.005
        or accept["turn_fourth_growth_chips_max"] != 0.005
        or compute["proof_cap_seconds"] != 180
        or compute["profile_cap_seconds"] != 900
        or compute["own_cap_seconds"] != 7200
        or compute["native_cap_seconds"] != 900
        or compute["peak_worker_rss_bytes_exclusive"] != MAX_RSS
        or compute["profile_work_label"] != PROFILE_WORK
        or compute["profile_repeats_per_path"] != 3
        or compute["profile_paths"] != 24
        or compute["workers"] != 2
        or compute["audit_32_case_forecast_seconds"] != 630.726
        or data["native"]["scalar_cases"] != 32
        or data["native"]["comparison_only"] is not True
        or data["native"]["tolerance_chips_exclusive"] != 1e-9
    ):
        raise ArithmeticError("frozen 80m study grid changed")
    for item in data["selection"]["games"]:
        if digest(root / item["path"]) != item["sha256"]:
            raise ArithmeticError("frozen known game changed")
    for name, expected in data["prerequisite_sha256"].items():
        if digest(root / name) != expected:
            raise ArithmeticError(f"pinned prerequisite changed: {name}")
    report: dict[str, Any] = json.loads(
        (root / "results/dcfr-final-residual-map/report/report.json").read_bytes()
    )
    if report["status"] != "informative" or len(report["rows"]) != 4:
        raise ArithmeticError("fixed residual row source changed")
    expected_rows = data["metrics"]["fixed_decision_rows"]
    for item in report["rows"]:
        if {
            street: item[street]["top_five_indices"] for street in ("turn", "river")
        } != expected_rows[item["game"]]:
            raise ArithmeticError("fixed candidate-ranked row set changed")
    return data
