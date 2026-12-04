"""Frozen PR #152 inputs, source pins and resource boundaries."""

import hashlib
import subprocess
from pathlib import Path

from high_spr_river_loss_redistribution.plan import GAMES as GAMES
from high_spr_river_loss_redistribution.plan import verify_manifest
from high_spr_street_splice.gate import source_fingerprint as previous_source

PROTOCOL = Path("docs/known-high-spr-splice-turn-loss.md")
PROTOCOL_HEAD = "b6f020070f98951aea6dc05e5ecac2d5aad1cfe9"
PROTOCOL_SHA256 = "f27d684532962f4f3e2c56df8bfdb3eb4658f95c0985b09b66efb825540e9d25"
PR151_HEAD = "ffbfded9d0345a41ff3f95fd7b774eb3dbff8b55"
PR151_SOURCE = "c4472321d8e269c5f0d80770acde1322aafbaa3003bb34458929ca55a4831eb2"
OUTPUT_ROOT = Path("results/known-high-spr-splice-turn-loss")
WORK_LABELS = (40_000_000, 80_000_000)
FIXED_DRY_IDS = (71, 0, 6730)
CAP_SECONDS = 900
PREP_CAP_SECONDS = 180
MAX_RSS_BYTES = 1_500_000_000
PRIOR_WHOLE_SECONDS = 128.00564970896812
FORECAST_SECONDS = 2 * (PRIOR_WHOLE_SECONDS + 120)
PINS = {
    "results/known-high-spr-dcfr-linear-average/report/manifest.json": (
        "e4b91147f2daa4207a4a739e0eb92c95147fefc9906e6be3668cd598a0942802",
        "report_published",
    ),
    "results/known-high-spr-dcfr-linear-average/own/manifest.json": (
        "9619bee94edb232d18b90812e82a6d25f2e1afa76322752e78eb4804da0d74c2",
        "own_published",
    ),
    "results/known-high-spr-street-splice/own/manifest.json": (
        "f43da6cce7dd2a3fd6d46212be7d9cc06e0b6c33f17f6f878efc52a3af3babf2",
        "own_published",
    ),
    "results/known-high-spr-street-splice/native/manifest.json": (
        "d8cbb11a8cb85470a1a8c1ddcb547a532b625564153c36492ada91e91f9ac6cb",
        "native_audited",
    ),
    "results/known-high-spr-street-splice/report/manifest.json": (
        "4a614d5190418b4412acc59c4285c96968488d8ed88b3bdea67394736cd56233",
        "report_published",
    ),
    "results/dcfr-high-spr-80m-new-physical/own/manifest.json": (
        "edc220e93c8809d9be7f203c71bf4bad335b5a4947baa84ea9c596cdcb789544",
        "own_published",
    ),
}
LOCK_SHA256 = "db5529861ae56225daaf8a18513013e52bee88ef667227855b719a7e1364250c"


def sha(raw: bytes) -> str:
    """Hash exact published bytes."""
    return hashlib.sha256(raw).hexdigest()


def require_inputs(root: Path) -> None:
    """Authenticate the protocol and all prior evidence before new readouts."""
    if sha((root / PROTOCOL).read_bytes()) != PROTOCOL_SHA256:
        raise ArithmeticError("PR152 prospective protocol bytes changed")
    for ancestor in (PROTOCOL_HEAD, PR151_HEAD):
        if subprocess.run(
            ["git", "merge-base", "--is-ancestor", ancestor, "HEAD"],
            cwd=root,
            check=False,
        ).returncode:
            raise ArithmeticError("published protocol/parent ancestry missing")
    if previous_source(root) != PR151_SOURCE:
        raise ArithmeticError("PR151 historical source pin changed")
    if sha((root / "uv.lock").read_bytes()) != LOCK_SHA256:
        raise ArithmeticError("committed dependency lock changed")
    for relative, (expected, status) in PINS.items():
        path = root / relative
        if sha(path.read_bytes()) != expected:
            raise ArithmeticError(f"published input manifest changed: {relative}")
        verify_manifest(path.parent, expected, status)
