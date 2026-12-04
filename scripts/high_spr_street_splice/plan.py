"""Frozen saved-policy identities and source prerequisites for PR151."""

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

from high_spr_river_loss_redistribution.plan import (
    GAMES,
    verify_manifest,
)
from high_spr_river_loss_redistribution.plan import (
    require_inputs as require_previous_inputs,
)

PROTOCOL = Path("docs/known-high-spr-street-splice.md")
PROTOCOL_HEAD = "18fe5cdad27b8adcac01f48a83ae592ee7965a21"
PROTOCOL_SHA256 = "7b80cf1f2d1e99b4f3e48e6366c6a57c34acabd37b870bd78f6370dc7d50c0d3"
AMENDMENT = Path("docs/known-high-spr-street-splice-amendment-1.md")
AMENDMENT_HEAD = "d7a810c5b97ea11eadb26cb747b73ac184b0ba17"
AMENDMENT_SHA256 = "11f7fa42bece636e9d3398d5db61bc9d1adf0b5f0b02355c11e0d70ae8f2ced4"
PR150_HEAD = "e887c5125f3e2695daf3e926eb3cb66c59b566c2"
PR150_SOURCE = "3c6cf28bee2fcdc9ca5324b4269c3762417aa7edb2e712e780411ee009a5eaed"
OUTPUT_ROOT = Path("results/known-high-spr-street-splice")
RUN_CAP_SECONDS = 900
MAX_RSS_BYTES = 1_500_000_000
WORK_LABELS = (40_000_000, 80_000_000)
CONTROL = Path("results/dcfr-high-spr-80m-new-physical/own/study")
LINEAR = Path("results/known-high-spr-dcfr-linear-average/own/study")
REPORT = Path("results/known-high-spr-dcfr-linear-average/report/result.json")
PINS = {
    "results/known-high-spr-river-loss-redistribution/raw/manifest.json": (
        "64edde4d0f4bbbc4fff669970993680648dec85123ee81f49b8ac8033c459961"
    ),
    "results/known-high-spr-river-loss-redistribution/report/manifest.json": (
        "b4ed6b63a0072b60433b734345837b240b059e52a7f333d6c24d157ec8737d69"
    ),
}


def sha(raw: bytes) -> str:
    """Hash exact bytes of a published source or record."""
    return hashlib.sha256(raw).hexdigest()


def require_inputs(root: Path) -> None:
    """Reject unpublished protocol or altered historical saved-policy evidence."""
    if sha((root / PROTOCOL).read_bytes()) != PROTOCOL_SHA256:
        raise ArithmeticError("PR151 prospective protocol bytes changed")
    if sha((root / AMENDMENT).read_bytes()) != AMENDMENT_SHA256:
        raise ArithmeticError("PR151 prospective amendment bytes changed")
    for ancestor in (PROTOCOL_HEAD, AMENDMENT_HEAD, PR150_HEAD):
        if subprocess.run(
            ["git", "merge-base", "--is-ancestor", ancestor, "HEAD"],
            cwd=root,
            check=False,
        ).returncode:
            raise ArithmeticError("required prospective ancestor missing")
    require_previous_inputs(root)
    from high_spr_river_loss_redistribution.gate import source_fingerprint

    if source_fingerprint(root) != PR150_SOURCE:
        raise ArithmeticError("PR150 historical source pin changed")
    for relative, expected in PINS.items():
        path = root / relative
        if sha(path.read_bytes()) != expected:
            raise ArithmeticError("PR150 published diagnostic archive changed")
        status = "completed_read_only" if "/raw/" in relative else "report_published"
        verify_manifest(path.parent, expected, status)


def average_grid(root: Path) -> dict[tuple[str, str, int], dict[str, Any]]:
    """Require the exact eight published average scores and snapshot hashes."""
    require_inputs(root)
    raw = json.loads((root / REPORT).read_bytes())
    rows = [row for row in raw["cases"] if row["readout"] == "average"]
    grid = {(row["game"], row["arm"], row["work_label"]): row for row in rows}
    expected = {
        (game, arm, work)
        for game in GAMES
        for arm in ("gamma2_control", "dcfr_1p5_0_1_linear_average")
        for work in WORK_LABELS
    }
    if raw["status"] != "completed" or len(rows) != 8 or set(grid) != expected:
        raise ArithmeticError("fixed eight parent averages changed")
    return grid
