"""Frozen identity and resource rules for the prospective issue #184 audit."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from public_allin_switch.policy import Style

ORIGINAL_COMMIT = "646e83f23f5abb2bca68eb617eb5d99e6498d04b"
PROTOCOL_COMMIT = "ecb090945e77d1375056c38b65ac9b28d6ddb405"
PROTOCOL = Path("docs/medium-fixed-audit-recovery.md")
OUTPUT = Path("results/medium-fixed-audit-recovery")
INPUT = OUTPUT / "input"
SOURCE = OUTPUT / "source-checks"
PROOF = OUTPUT / "proof"
PROFILE = OUTPUT / "profile"
ADMISSION = OUTPUT / "admission"
AUDIT = OUTPUT / "audit"
GAMES = (
    "medium_dry_oop_a",
    "medium_wet_oop_a",
    "medium_dry_oop_b",
    "medium_wet_oop_b",
)
ARMS = ("signed_full_exact_turn_river", "standard_dcfr_1p5_0_2_exact_turn_river")
STYLES: tuple[Style, ...] = ("passive", "pressure", "uniform")
WORK = 80_144_862
POT_CHIPS = 36
TOLERANCE_CHIPS = 1e-9
RSS_CAP_BYTES = 1_500_000_000
PROFILE_CAP_SECONDS = 180
AUDIT_CAP_SECONDS = 900
AUDIT_WORK_SECONDS = 780
ARM_CAP_SECONDS = 90
LOCK_SHA256 = "db5529861ae56225daaf8a18513013e52bee88ef667227855b719a7e1364250c"
ORIGINAL_SHA256 = {
    "results/medium-fixed-opponent-transfer/own/manifest.json": (
        "4433bc9a2596520c384ff6f06c4e9705a9b6b358b9bc1cd9f02ca94934a76478"
    ),
    "results/medium-fixed-opponent-transfer/returns/manifest.json": (
        "6df258f60147226b3e50f3e4d5cf5f117451ef0bf2877a0da17c801f6ce92af1"
    ),
    "results/medium-fixed-opponent-transfer/native/manifest.json": (
        "aa15d7a74e30e23d83e30097b72a4cca2bb79f96a9923e6fd8be28850c65c6a8"
    ),
    "results/medium-fixed-opponent-transfer/native/failure.json": (
        "1c4edfd98c4c116af6028108f5a68291c39386ec233a80d27b8586b5b321ea83"
    ),
    "results/medium-fixed-opponent-transfer/native-admission/manifest.json": (
        "f5c5fb5fe72bd40fc160b41e85fc18f5f8db7616601f9f7f606f7200fa3da655"
    ),
}
HISTORICAL_SHA256 = {
    "scripts/known_turn_standard_dcfr/capture.py": (
        "571e3874405a9fbac12bf022795922a56f2aa39f2a47f49f1601252000c06d0a"
    ),
    "scripts/known_turn_standard_dcfr/learning_kernel.py": (
        "04bcf6b8de7f4bb21ef527c50ca7810f1617516e94e4bf628493250af7e65cf2"
    ),
}


def digest(data: bytes) -> str:
    """Hash exact bytes; no JSON reserialization is permitted for source pins."""
    return hashlib.sha256(data).hexdigest()


def final_snapshot_path(index: int) -> str:
    """Return the sole final 80m readout path in frozen S,D path order."""
    if not 0 <= index < 8:
        raise ValueError("outside fixed eight-arm cohort")
    kind = "linear_average" if index % 2 == 0 else "average"
    folder = f"results/medium-fixed-opponent-transfer/own/study/path{index:02d}"
    return f"{folder}/80000000-{kind}.json.gz"


def original_input_paths() -> tuple[str, ...]:
    """Select the 32 published files by identity and path, never by score."""
    prefix = "results/medium-fixed-opponent-transfer"
    paths = [
        "configs/medium-fixed-opponent-transfer-freeze.json",
        *(
            f"configs/medium-fixed-opponent-transfer-spots/{game}.json"
            for game in GAMES
        ),
        f"{prefix}/own/manifest.json",
        f"{prefix}/own/result.json",
        *(f"{prefix}/own/study/path{i:02d}/summary.json" for i in range(8)),
        *(final_snapshot_path(i) for i in range(8)),
        f"{prefix}/returns/manifest.json",
        f"{prefix}/returns/summary.json",
        *(f"{prefix}/returns/{game}.json" for game in GAMES),
        *ORIGINAL_SHA256.keys(),
    ]
    unique = tuple(dict.fromkeys(paths))
    if len(unique) != 32:
        raise ArithmeticError("fixed input inventory changed")
    return unique


def manifest_entries(raw: bytes) -> dict[str, str]:
    """Authenticate unique relative paths in an original own/return manifest."""
    value: dict[str, Any] = json.loads(raw)
    files = value["files"]
    if not isinstance(files, list):
        raise ArithmeticError("invalid original manifest")
    entries: dict[str, str] = {}
    for row in files:
        name = row["file"]
        sha = row["sha256"]
        if (
            not isinstance(name, str)
            or not isinstance(sha, str)
            or len(sha) != 64
            or name in entries
            or name.startswith("/")
            or ".." in Path(name).parts
        ):
            raise ArithmeticError("duplicate or unsafe original manifest entry")
        entries[name] = sha
    return entries
