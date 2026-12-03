"""Frozen inputs, archive authentication and source bounds for PR150."""

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

from high_spr_dcfr_linear_average.gate import (
    source_fingerprint as historical_fingerprint,
)
from high_spr_dcfr_linear_average.plan import require_control_archive

ROOT_NAME = "known-high-spr-river-loss-redistribution"
OUTPUT_ROOT = Path("results") / ROOT_NAME
PROTOCOL = Path("docs/known-high-spr-average-loss-redistribution.md")
PROTOCOL_SHA256 = "71f5f8de0192e5a88f9d9fc3a6d85c9e684b237b96f7494718844d02302e3957"
PR149_HEAD = "789ab19e92c678b68bbb374e39e1d48b597d9591"
PR149_SOURCE = "288e09ffc700955d668a125a4adf7ea86079b4c3c9e18df9d9fab9a280be7460"
REPORT_SECONDS = 128.00564970896812
CAP_SECONDS = 900
MAX_RSS_BYTES = 1_500_000_000
GAMES = ("high_dry_oop_a", "high_wet_ip_b")
FIXED_IDS = {
    "high_dry_oop_a": (71, 0, 6730),
    "high_wet_ip_b": (
        2,
        71,
        131,
        191,
        491,
        551,
        611,
        671,
        731,
        791,
        851,
        911,
        971,
        1331,
        1391,
        1451,
        1511,
        1571,
        1631,
        1691,
        1751,
        2051,
        2111,
        2291,
        2351,
        2411,
        3165,
        3195,
        3795,
        3825,
        5420,
        4035,
    ),
}
PINS = {
    "results/dcfr-high-spr-80m-new-physical/own/manifest.json": (
        "edc220e93c8809d9be7f203c71bf4bad335b5a4947baa84ea9c596cdcb789544"
    ),
    "results/known-high-spr-dcfr-linear-average/own/manifest.json": (
        "9619bee94edb232d18b90812e82a6d25f2e1afa76322752e78eb4804da0d74c2"
    ),
    "results/known-high-spr-dcfr-linear-average/report/manifest.json": (
        "e4b91147f2daa4207a4a739e0eb92c95147fefc9906e6be3668cd598a0942802"
    ),
    "results/known-high-spr-dcfr-linear-average/final-checks/manifest.json": (
        "23c390e2ddd6b15cfc68ab65ecd40da010cb52073da3ba4942dc421edddfecd5"
    ),
    "results/known-high-spr-dcfr-linear-average/native/manifest.json": (
        "3ba320fd2aff4fda75b6a252cea83eb59299d86d133c96fe7556fe2e88fc4792"
    ),
    "uv.lock": "db5529861ae56225daaf8a18513013e52bee88ef667227855b719a7e1364250c",
}


def sha(raw: bytes) -> str:
    """Return a content digest for an immutable published record."""
    return hashlib.sha256(raw).hexdigest()


def verify_manifest(
    path: Path, expected_sha: str, expected_status: str
) -> dict[str, Any]:
    """Authenticate every member; reject missing, altered or escaping records."""
    raw = (path / "manifest.json").read_bytes()
    if sha(raw) != expected_sha:
        raise ArithmeticError("pinned archive manifest changed")
    manifest: dict[str, Any] = json.loads(raw)
    if manifest.get("status") != expected_status:
        raise ArithmeticError("pinned archive status changed")
    members = manifest.get("files")
    if not isinstance(members, list) or not members:
        raise ArithmeticError("pinned archive member inventory missing")
    seen: set[str] = set()
    for row in members:
        if not isinstance(row, dict):
            raise ArithmeticError("invalid pinned archive member")
        name = row.get("file")
        if not isinstance(name, str) or name in seen:
            raise ArithmeticError("duplicate or invalid pinned archive member")
        relative = Path(name)
        if relative.is_absolute() or ".." in relative.parts or len(relative.parts) == 0:
            raise ArithmeticError("pinned archive member escapes root")
        file = path / relative
        if not file.is_file() or file.is_symlink():
            raise ArithmeticError("pinned archive member missing or linked")
        data = file.read_bytes()
        if len(data) != row.get("bytes") or sha(data) != row.get("sha256"):
            raise ArithmeticError("pinned archive member bytes changed")
        seen.add(name)
    present = {
        item.relative_to(path).as_posix()
        for item in path.rglob("*")
        if item.is_file() and item.name != "manifest.json"
    }
    if seen != present:
        raise ArithmeticError("pinned archive has extra or missing members")
    return manifest


def require_inputs(root: Path) -> None:
    """Bind all saved evidence, prior source ancestry and control policies."""
    if sha((root / PROTOCOL).read_bytes()) != PROTOCOL_SHA256:
        raise ArithmeticError("prospective protocol changed")
    for relative, digest in PINS.items():
        if sha((root / relative).read_bytes()) != digest:
            raise ArithmeticError(f"pinned input changed: {relative}")
    source = root / "results/known-high-spr-dcfr-linear-average"
    for name, status in (
        ("own", "own_published"),
        ("native", "native_audited"),
        ("report", "report_published"),
        ("final-checks", "final_qualified"),
    ):
        verify_manifest(
            source / name,
            PINS[f"results/known-high-spr-dcfr-linear-average/{name}/manifest.json"],
            status,
        )
    verify_manifest(
        root / "results/dcfr-high-spr-80m-new-physical/own",
        PINS["results/dcfr-high-spr-80m-new-physical/own/manifest.json"],
        "own_published",
    )
    require_control_archive(root)
    if historical_fingerprint(root) != PR149_SOURCE:
        raise ArithmeticError("PR149 tested source fingerprint changed")
    head = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=root, text=True
    ).strip()
    if subprocess.call(
        ["git", "merge-base", "--is-ancestor", PR149_HEAD, head], cwd=root
    ):
        raise ArithmeticError("PR149 published source not ancestral")


def forecast_from_prior(root: Path) -> dict[str, float | str]:
    """Use the complete prior report runtime as a conservative replay allowance."""
    require_inputs(root)
    record = json.loads(
        (
            root / "results/known-high-spr-dcfr-linear-average/report/report-exit.json"
        ).read_bytes()
    )
    seconds = record.get("elapsed_seconds")
    if (
        seconds != REPORT_SECONDS
        or record.get("exit_code") != 0
        or record.get("timed_out")
    ):
        raise ArithmeticError("pinned prior report clock changed")
    bound = 2 * (seconds + 120)
    return dict(
        status="admitted" if bound < CAP_SECONDS else "rejected",
        prior_report_whole_seconds=seconds,
        strict_bound_seconds=bound,
        whole_trace_cap_seconds=CAP_SECONDS,
        rule="2*(pinned_complete_16_case_report_seconds+120)<900",
    )
