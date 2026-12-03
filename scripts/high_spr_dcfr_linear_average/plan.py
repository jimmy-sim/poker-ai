"""Bind two known high-SPR inputs and immutable gamma-two control evidence."""

import gzip
import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

from dcfr_high_spr_80m_new_physical.plan import context as historical_context
from pr145_saved_decision_diagnosis import verify_members
from turn_exact_transfer.learning import PathSpec

from poker_ai.postflop.controlled_scoring import ScoringContext

PROTOCOL = Path("docs/known-high-spr-dcfr-linear-average.md")
PROTOCOL_HEAD = "c7d1040bc3ff70ca7b1de8d4e1ea8121e4e912ab"
GAMES = ("high_dry_oop_a", "high_wet_ip_b")
LABELS = (40_000_000, 80_000_000)
ARM = "dcfr_1p5_0_1_linear_average"
CONTROL = "historical_dcfr_isolated_accounting_candidate"
SOURCE_ROOT = Path("scripts/high_spr_dcfr_linear_average")
OUTPUT_ROOT = Path("results/known-high-spr-dcfr-linear-average")
MAX_RSS = 1_500_000_000
PINS = {
    Path(
        "results/dcfr-high-spr-80m-new-physical/own/manifest.json"
    ): "edc220e93c8809d9be7f203c71bf4bad335b5a4947baa84ea9c596cdcb789544",
    Path(
        "results/pr144-report-recovery/report/manifest.json"
    ): "2cc5fcec7fb2644e73bdb0fb5fea96d989ba18e8daaa44f5f05ae75f2db57fc9",
    Path(
        "results/pr147-saved-checkpoint-persistence/raw/manifest.json"
    ): "22aef8ada6045b5d66b136d125c0f8a9ca002a3354547c6e69e623f8b684ed4a",
    Path(
        "results/pr147-saved-checkpoint-persistence/final-checks/manifest.json"
    ): "68e7783d660791739aecc985441821f8cb137f2d4f8e5a0fb6367cb585b5b9d3",
    Path(
        "results/dcfr-high-spr-80m-new-physical/native/manifest.json"
    ): "427c7310890dfa1697d105856a4f9eceafef2ef13338670f89f4c3fc571979d8",
    Path(
        "results/dcfr-high-spr-80m-new-physical/native/audit-exit.json"
    ): "df7e6bc9406d18e5696b1cf4fafd2cac148e4615497700db527c3804bae0e3a7",
    Path(
        "results/known-high-spr-dcfr-linear-average/source-checks/manifest.json"
    ): "c8032b910e3f020602da6d6797919ed503cdf988555c32c6b0620a312a8056be",
    Path(
        "results/known-high-spr-dcfr-linear-average/failed-proof/manifest.json"
    ): "9421b435c316da05dab55507c303bc2a3ea9f93a9ca8dc4473f9fef0c17d04fb",
    Path(
        "configs/dcfr-high-spr-80m-new-physical-spots/high_dry_oop_a.json"
    ): "b4cd7a58c83752216ee639583a8ce2143df62523e8838ff848ebcaad8b5d29b8",
    Path(
        "configs/dcfr-high-spr-80m-new-physical-spots/high_wet_ip_b.json"
    ): "464a40467ae57bfe298833c4ed4de8530aaaa4a4b4f826af774e32cd035eefa9",
    Path("uv.lock"): "db5529861ae56225daaf8a18513013e52bee88ef667227855b719a7e1364250c",
}
CONTROL_WORK = {
    ("high_dry_oop_a", 40_000_000): 40_004_124,
    ("high_dry_oop_a", 80_000_000): 80_008_248,
    ("high_wet_ip_b", 40_000_000): 40_058_284,
    ("high_wet_ip_b", 80_000_000): 80_050_026,
}
CONTROL_POLICIES = {
    (
        "high_dry_oop_a",
        40_000_000,
        "current",
    ): "a7b5dbef9a110667f8539ba6e61fff818eb4b5ea6cd78deff2728c6d8087635a",
    (
        "high_dry_oop_a",
        40_000_000,
        "average",
    ): "b1d4788911d7ee65a1a5c992066f736fd6d1a47694a44d4369abbc908edf5ba5",
    (
        "high_dry_oop_a",
        80_000_000,
        "current",
    ): "4920a0ff7da6c980a1b3db843cbdf043949247b6c28d97953ad3c17fc0e05a73",
    (
        "high_dry_oop_a",
        80_000_000,
        "average",
    ): "2726e8364bfcaf1f860c0515cecc355d89fb34dbf9962ea0472048e8b0096339",
    (
        "high_wet_ip_b",
        40_000_000,
        "current",
    ): "5360ed0edd1aff41882ae6e3ccbe6d540fba5904c91d9cfb4ed1aa091ce6a963",
    (
        "high_wet_ip_b",
        40_000_000,
        "average",
    ): "4322ee2539bd86ada01e7192f3ccc3c28ce29bb4dc5036a31d215974ea0d1c6f",
    (
        "high_wet_ip_b",
        80_000_000,
        "current",
    ): "ea5b85dbb084c19320d9966cb6dab9c8818e8f5847203d8bc2dab73f345b1d8d",
    (
        "high_wet_ip_b",
        80_000_000,
        "average",
    ): "05782632e1bae1253e598d2eda62c6894c44ec9e82d8b71403b6ce57995a4411",
}


def sha256(raw: bytes) -> str:
    """Hash exact published bytes."""
    return hashlib.sha256(raw).hexdigest()


def paths() -> tuple[PathSpec, ...]:
    """Use both prospectively fixed known cases in their declared order."""
    return tuple(PathSpec(index, game, ARM) for index, game in enumerate(GAMES))


def require_protocol(root: Path) -> None:
    """Reject changed protocol or historical archived inputs and results."""
    if (root / PROTOCOL).read_bytes() != subprocess.check_output(
        ["git", "show", f"{PROTOCOL_HEAD}:{PROTOCOL.as_posix()}"], cwd=root
    ):
        raise ArithmeticError("prospective gamma-one protocol changed")
    if subprocess.run(
        ["git", "merge-base", "--is-ancestor", PROTOCOL_HEAD, "HEAD"],
        cwd=root,
        check=False,
    ).returncode:
        raise ArithmeticError("protocol publication missing from ancestry")
    for relative, expected in PINS.items():
        if sha256((root / relative).read_bytes()) != expected:
            raise ArithmeticError(f"pinned gamma-one prerequisite changed: {relative}")


def require_control_archive(root: Path) -> dict[tuple[str, int, str], dict[str, Any]]:
    """Authenticate every original own policy before selecting eight controls."""
    require_protocol(root)
    own = root / "results/dcfr-high-spr-80m-new-physical/own"
    report = root / "results/pr144-report-recovery/report"
    if (
        verify_members(own)["status"] != "own_published"
        or verify_members(report)["status"] != "verified_data_only"
    ):
        raise ArithmeticError("saved gamma-two controls incomplete")
    raw: dict[str, Any] = json.loads(
        gzip.decompress((report / "raw-report.json.gz").read_bytes())
    )
    if raw["status"] != "completed":
        raise ArithmeticError("recovered control report incomplete")
    selected: dict[tuple[str, int, str], dict[str, Any]] = {}
    for row in raw["cases"]:
        if row["game"] not in GAMES or row["arm"] != CONTROL:
            continue
        key = (row["game"], row["work_label"], row["readout"])
        if (
            key in selected
            or row["seed"] != 0
            or row["actual_node_work"] != CONTROL_WORK[(key[0], key[1])]
            or row["policy_sha256"]
            != CONTROL_POLICIES[
                (key[0], key[1], "current" if key[2] == "current" else "average")
            ]
        ):
            raise ArithmeticError("saved gamma-two control identity changed")
        selected[key] = row
    expected = {
        (game, work, readout)
        for game in GAMES
        for work in LABELS
        for readout in ("current", "average")
    }
    if len(selected) != 8 or set(selected) != expected:
        raise ArithmeticError("saved gamma-two control grid changed")
    return selected


def context(root: Path, game: str) -> ScoringContext:
    """Build exactly one of the frozen high-SPR physical scoring contexts."""
    if game not in GAMES:
        raise ValueError("outside two known high-SPR games")
    return historical_context(root, game)
