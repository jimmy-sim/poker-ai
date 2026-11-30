"""Bind the prospectively published final DCFR residual-map inputs."""

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

from known_turn_standard_dcfr.plan import GAMES

CONFIG = Path("configs/dcfr-final-residual-map.json")
PROTOCOL = Path("docs/dcfr-final-residual-map.md")
PROTOCOL_COMMIT = "bbde54e55d59d444b4de8b47e2a725b3d86ceb09"
CONFIG_SHA256 = "2f5fb6c91bfecbc8d5bb8a59d0aa9aecfaa9027f3fbe8c37d27888220562aee6"
PROTOCOL_SHA256 = "fc74c8aa890f153b2f5a3c21780b83fe11d79692a7a85292a7634a8ad30827ee"


def digest(path: Path) -> str:
    """Return SHA-256 of a published byte stream."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def contract(root: Path) -> dict[str, Any]:
    """Reject changed protocol, historical inputs or fixed diagnostic rules."""
    if (
        digest(root / CONFIG) != CONFIG_SHA256
        or digest(root / PROTOCOL) != PROTOCOL_SHA256
    ):
        raise ArithmeticError("published final residual protocol changed")
    for path in (CONFIG, PROTOCOL):
        if (root / path).read_bytes() != subprocess.check_output(
            ["git", "show", f"{PROTOCOL_COMMIT}:{path.as_posix()}"], cwd=root
        ):
            raise ArithmeticError("protocol differs from published Git commit")
    data: dict[str, Any] = json.loads((root / CONFIG).read_bytes())
    if (
        data["issue"] != 4
        or tuple(data["games"]) != GAMES
        or data["candidate_arm"] != "standard_dcfr_1p5_0_2_exact_turn_river"
        or data["readout"] != "average"
        or data["work_label"] != 40_000_000
        or len(data["policy_paths"]) != 4
        or data["exact_rows_per_game"] != 8340
        or data["initial_pot_chips"] != 36
        or data["rng_used"] is not False
        or data["arithmetic_tolerance_chips"] != 1e-9
        or data["row_nonnegative_slack_chips"] != 1e-12
        or data["dominant_street_share"] != 0.60
        or data["concentrated_top_ten_share"] != 0.50
        or data["ranked_rows_per_street"] != 5
        or data["forecast_seconds"] != 688.326
        or data["proof_cap_seconds"] != 180
        or data["own_cap_seconds"] != 900
        or data["peak_rss_bytes_exclusive"] != 1_500_000_000
    ):
        raise ArithmeticError("fixed final residual-map grid changed")
    for index, item in enumerate(data["policy_paths"]):
        expected = (
            "results/known-turn-standard-dcfr/own/study/"
            f"path{index:02d}/40000000-average.json.gz"
        )
        if item["path"] != expected or digest(root / expected) != item["sha256"]:
            raise ArithmeticError("fixed final DCFR policy changed")
        mass = expected.replace("-average.json.gz", "-average-mass.json.gz")
        if digest(root / mass) != item["mass_sha256"]:
            raise ArithmeticError("fixed final DCFR average mass changed")
    for field, name in (
        (
            "prior_own_manifest_sha256",
            "results/known-turn-standard-dcfr/own/manifest.json",
        ),
        ("prior_report_sha256", "results/known-turn-standard-dcfr/report/report.json"),
        (
            "prior_report_manifest_sha256",
            "results/known-turn-standard-dcfr/report/manifest.json",
        ),
        (
            "mixture_own_manifest_sha256",
            "results/known-mixture-residual-map/own/manifest.json",
        ),
        ("lock_sha256", "uv.lock"),
    ):
        if digest(root / name) != data[field]:
            raise ArithmeticError(f"fixed prerequisite changed: {name}")
    return data
